"""kworb Spotify chart snapshots + open Kalshi music ladders (read-only research; H141/H142 in the kalshi-edge repo).

kworb.net keeps only ~30 days of daily Spotify chart history, so Spotify-linked Kalshi ladders (Luminate first-week
album streams / units, Billboard #1 races, Luminate yearly artist streams) cannot be tested historically. This job records
the tracker going forward, with the time each chart was first seen (the publication lag is otherwise unknown).

Each run:
  1. fetches kworb's Spotify daily and weekly chart pages for US and Global (4 requests, 2 s apart) and parses every row
     (position, artist / track ids, streams, 7-day, totals...). A `fetch` line is written every run (chart date seen,
     HTTP code, row count, table hash, fetch time); the full `chart` rows only when the (page, chart date, hash) is new
     since the last stored one (STATE json), so an unchanged chart is not stored eight times a day;
  2. lists open and recently closed events of the music series below with nested markets (public API, no key) and writes
     one `kalshi` line per market (top of book, last, volume, open interest, result).

Output: OUT/kworb_<UTC stamp>.jsonl. No key, no orders. Usage: python kworb_watch.py OUT_DIR STATE_JSON
"""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
KWORB = "https://kworb.net/spotify/country/"
PAGES = ["us_daily", "global_daily", "us_weekly", "global_weekly"]
UA = "kalshi-recorder-research/0.1 (read-only, chart snapshot every 3 h; github.com/cheeseian/kalshi-recorder)"
# Luminate first-week album ladders, Billboard races, Luminate yearly artist streams, and the (currently dormant) Spotify
# chart ladders, recorded if Kalshi lists them again.
SERIES = ["KXALBUMSTREAMS", "KXALBUMEQUIV", "KXPUREALBUMS", "KXTOPSONG", "KXBILLBOARDRUNNERUPSONG", "KXTOPALBUM",
          "KXBILLBOARDRUNNERUPALBUM", "KXARTISTSTREAMSY", "KXSPOTIFYD", "KXSPOTIFYGLOBALD", "KXSPOTSTREAMSUSA",
          "KXSPOTSTREAMGLOBAL", "KXSPOTIFYW", "KXSPOTIFYARTISTD", "KXSPOTIFYALBUMW"]
CLOSED_KEEP_S = 3 * 86400
PAUSE = 2.0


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
                time.sleep(5 * (i + 1)); continue
            return e.code, ""
        except Exception as e:
            last = e; time.sleep(5 * (i + 1))
    print("fetch failed", url, repr(last), flush=True)
    return None, ""


def text(c):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip()


def parse_chart(html):
    """-> (chart date 'YYYY/MM/DD' or None, rows). Rows keep every column by header name plus artist / track ids."""
    m = re.search(r'class="pagetitle">(.*?)</span>', html, re.S)
    title = text(m.group(1)) if m else ""
    d = re.search(r"(\d{4}/\d\d/\d\d)", title)
    i = html.find("<table"); j = html.find("</table>", i)
    if i < 0: return (d.group(1) if d else None), title, []
    t = html[i:j]
    head = [text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", t, re.S)]
    rows = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
        if len(cells) < 3: continue
        rec = {h or f"c{k}": text(c) for k, (h, c) in enumerate(zip(head, cells))}
        rec["track_id"] = (re.findall(r'track/([A-Za-z0-9]+)\.html', r) or [None])[0]
        rec["artist_ids"] = re.findall(r'artist/([A-Za-z0-9]+)\.html', r)
        rows.append(rec)
    return (d.group(1) if d else None), title, rows


def kalshi_events():
    evs = []
    for s in SERIES:
        for st in ("open", "closed"):
            cur = ""
            while True:
                q = urllib.parse.urlencode({"series_ticker": s, "status": st, "with_nested_markets": "true", "limit": 200, "cursor": cur})
                code, body = get(f"{KALSHI}/events?{q}"); time.sleep(1.0)
                if code != 200:
                    print("kalshi events", s, st, code, flush=True); break
                d = json.loads(body); evs += [dict(e, _status=st, _series=s) for e in d.get("events", [])]
                cur = d.get("cursor") or ""
                if not cur: break
    now = time.time(); out = []
    for e in evs:
        ms = e.get("markets") or []
        if not ms: continue
        close = max(_ts(m.get("close_time")) for m in ms)
        if e["_status"] == "closed" and now - close > CLOSED_KEEP_S: continue
        out.append(e)
    return out


def _ts(s):
    try: return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception: return 0.0


def main(out_dir, state_path):
    os.makedirs(out_dir, exist_ok=True)
    state = json.load(open(state_path)) if os.path.exists(state_path) else {}
    run_ts = time.time(); stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(run_ts)); lines = []
    for p in PAGES:
        t0 = time.time(); code, html = get(KWORB + p + ".html", accept="text/html"); time.sleep(PAUSE)
        date, title, rows = parse_chart(html) if code == 200 else (None, "", [])
        h = hashlib.sha1(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16] if rows else None
        new = bool(rows) and state.get(p, {}).get("hash") != h
        lines.append({"type": "fetch", "page": p, "fetch_ts": round(t0, 3), "http": code, "chart_date": date, "title": title,
                      "rows": len(rows), "hash": h, "new": new})
        if new:
            lines.append({"type": "chart", "page": p, "fetch_ts": round(t0, 3), "chart_date": date, "title": title, "hash": h, "rows": rows})
            state[p] = {"hash": h, "chart_date": date, "first_seen_ts": round(t0, 3)}
    for ev in kalshi_events():
        for mk in ev.get("markets") or []:
            lines.append({"type": "kalshi", "fetch_ts": round(run_ts, 3), "series": ev["_series"], "event": ev["event_ticker"],
                          "event_title": ev.get("title"), "sub_title": ev.get("sub_title"), "ticker": mk["ticker"],
                          "title": mk.get("title"), "strike": mk.get("floor_strike"), "yes_sub_title": mk.get("yes_sub_title"),
                          "status": mk.get("status"), "yes_bid": mk.get("yes_bid_dollars"), "yes_ask": mk.get("yes_ask_dollars"),
                          "yes_bid_size": mk.get("yes_bid_size_fp"), "yes_ask_size": mk.get("yes_ask_size_fp"), "last": mk.get("last_price_dollars"),
                          "volume": mk.get("volume_fp"), "volume_24h": mk.get("volume_24h_fp"), "oi": mk.get("open_interest_fp"),
                          "open_time": mk.get("open_time"), "close_time": mk.get("close_time"), "result": mk.get("result")})
    with open(os.path.join(out_dir, f"kworb_{stamp}.jsonl"), "w") as f:
        for r in lines: f.write(json.dumps(r, separators=(",", ":")) + "\n")
    with open(state_path, "w") as f: json.dump(state, f, indent=1, sort_keys=True)
    fx = [r for r in lines if r["type"] == "fetch"]
    print(stamp, " ".join(f"{r['page']}:{r['http']}:{r['chart_date']}:{r['rows']}{'*' if r['new'] else ''}" for r in fx),
          "kalshi markets", sum(1 for r in lines if r["type"] == "kalshi"), flush=True)
    if not any(r["rows"] for r in fx): sys.exit("no kworb chart parsed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
