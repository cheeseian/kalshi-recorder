"""Daily paper check of the H149 / H161 / H146 forward tests (monitoring, not a trial).

Pre-registered in kalshi-edge strategies/paper_check/spec.md (committed before any output). Official verdicts stay the
scheduled evaluations: H146-prosp 2027-03-31, H149-prosp 2027-04-30, H161-prosp 2027-05-01.

- H149: re-derives what the frozen prospective rule (kalshi-edge strategies/H149_far_otm_5pm_maker/prospective_spec.md
  + amendment 1; common.py / run.py) would have quoted for each 17:00 ET expiry from public data, counts print-through
  fills on public trades, runs the L2 queue cross-check on the recorder's ladder5pm-l2 / cryptoshort-l2 assets, and
  flags every difference from the dry pilot runner's logged decisions (pilot-data). H149-prosp and H161-prosp forbid
  interim P&L looks, so NO P&L, settlement result, losing-fill count or P&L-based kill status is computed or written:
  only orders, fill counts, fill-dates, contracts at risk, data integrity and L2 mechanics.
- H161: W/H vs weekday tags on the H149 expiries (counts only).
- H146: summary of the paper shadow (data-h146-shadow) and the dry runner's drift from prospective_spec.md, plus the
  eligible-universe runway from public /markets.

Never places orders, no Kalshi key (unauthenticated GETs), never touches pilot/ or pilot-data.

  python3 sim/paper_check.py --pilot <pilot-data checkout> --shadow <data-h146-shadow>/h146_shadow --out <dir>
                             --l2 <asset dir> [--fetch] [--delete]
"""
import argparse
import datetime as dt
import gzip
import json
import math
import os
import statistics
import subprocess
import sys
import urllib.parse
import urllib.request
import zlib
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pub_api  # noqa: E402

REPO = "cheeseian/kalshi-recorder"
ET = ZoneInfo("America/New_York")
EPS = 1e-9
BINANCE = os.environ.get("PAPER_BINANCE_BASE", "https://data-api.binance.vision")

# ---------------------------------------------------------------- H149 (frozen rule constants)
COINS = {"KXBTCD": "BTCUSDT", "KXETHD": "ETHUSDT"}
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
H149_FIRST, H149_LAST = dt.date(2026, 12, 23), dt.date(2027, 4, 30)
L_H, K_SD, N = 4, 1.5, 10.0
PILOT_SIZE = 2.0                                   # pilot_proposal.md (known difference from the spec's 10)
L2_TAGS = ("ladder5pm-l2-", "cryptoshort-l2-")     # preference order
L2_GIVEUP_S = 2 * 86400
SEALED = ("result", "pnl", "settle_value", "losing")   # never written for H149 / H161

# H161 day classes (spec, fixed list)
NYSE_CLOSED = {"2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26"}

# ---------------------------------------------------------------- H146
H146_SERIES = ["KXBTCMAXMON", "KXBTCMINMON", "KXETHMAXMON", "KXETHMINMON", "KXBTCMAXY", "KXBTCMINY", "KXETHMAXY",
               "KXETHMINY", "KXBTCY", "KXETHY", "KXBTCPRICE", "KXBTCMAX100", "KXBTCMAX150", "KXBTCMAXW"]
# the runner's list (pilot/h146.py SERIES); equal to the spec's since 2026-12-25 (KXBTCMAX100/150/MAXW added)
PILOT_H146_SERIES = {"KXBTCMAXY", "KXBTCMINY", "KXETHMAXY", "KXETHMINY", "KXBTCMAXMON", "KXBTCMINMON", "KXETHMAXMON",
                     "KXETHMINMON", "KXBTCY", "KXETHY", "KXBTCPRICE", "KXBTCMAX100", "KXBTCMAX150", "KXBTCMAXW"}
H146_OFFSET, H146_MIN, H146_DAYS, H146_SPREAD = 0.25, 0.10, 3.0, 0.30
H146_HALF_ABOVE = 0.60
# Shards the dry runner and shadow cover (pilot.yml PILOT_H146_SHARDS): 0 and 2 since 2026-12-30, when shard 0 emptied
# (shadow/spec.md amendment 2026-12-30). Paper copies have no collateral, so the shard does not change the rule.
H146_PAPER_SHARDS = (0, 2)
# Deliberate deviations of the dry runner from prospective_spec.md that the owner approved with the pilot proposal
# (2026-12-23, "H146: your proposed pilot, at most $5 at risk"). Counted under approved_* keys, NOT as drift, since
# 2026-12-28 (before: missing_veto / missing_cap / size_not_1 counted them as drift).
H146_APPROVED = {
    "approved_veto": "DVOL veto (pilot_proposal.md Rule: skip a bid when the model puts the side's fair below bid + 5c)",
    "approved_cap": "$5 at-risk cap (pilot_proposal.md Size; spec bids left out because the cap was full)",
    "approved_half_size": "0.5 contract when the price is > 60c (pilot_proposal.md Size: 'fractional (0.5) when the price is > 60c')",
    "approved_quote_gap": "hour-H mid from the live book, not the recorded L2 book (inherent to live trading; measured "
                          "against the hour-H candle mid the runner logs since 2026-12-28)",
}
SHADOW_STALE_S = 30 * 3600


def iso(t):
    return None if t is None else dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def key(p):
    return int(round(float(p) * 10000))


# ================================================================ H149 rule (copied from the frozen common.py / run.py)
def event_ticker(series, d):
    return f"{series}-{d:%y}{MON[d.month - 1]}{d:%d}17"


def close_ts(d):
    return dt.datetime(d.year, d.month, d.day, 17, tzinfo=ET).timestamp()


def day_class(d):
    """H161: 'wh' (weekend, Dec 24 - Jan 1, NYSE full closure) or 'weekday'."""
    if d.weekday() >= 5 or (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day == 1) or d.isoformat() in NYSE_CLOSED:
        return "wh"
    return "weekday"


def decision(bars, t):
    """common.decision: S0 = last 1m close ending at or before t; sd = sqrt(mean r^2 of 1,440 1m log returns) x
    sqrt(240). bars: [{t (open, s), h, c}] sorted. None on a spot gap."""
    ends = [b["t"] + 60 for b in bars]
    i = max((j for j, e in enumerate(ends) if e <= t + EPS), default=-1)
    if i < 1440:
        return None
    w = bars[i - 1440:i + 1]
    if w[0]["t"] + 60 < t - 1441 * 60 - 120 or w[-1]["t"] + 60 < t - 120:
        return None
    r = [math.log(w[j]["c"] / w[j - 1]["c"]) for j in range(1, len(w))]
    return float(w[-1]["c"]), math.sqrt(sum(x * x for x in r) / len(r)) * math.sqrt(L_H * 60)


def far_strike(strikes, S0, sd, k=K_SD):
    kst = S0 * math.exp(k * sd)
    c = [s for s in sorted(strikes) if s >= kst]
    return c[0] if c else None


def cancel_time(bars, t, S0, K, T):
    """close + 2 s of the first 1m bar opening at or after t whose high >= S0 + 0.5 (K - S0); else T."""
    lvl = S0 + 0.5 * (K - S0)
    for b in bars:
        if b["t"] >= t - EPS and b["t"] + 60 <= T + 60 and b["h"] >= lvl:
            return min(T, b["t"] + 60 + 2)
    return T


def quote(candles, t):
    best = None
    for c in candles or []:
        e = c["end_period_ts"]
        if t - 1800 <= e <= t and (best is None or e > best["end_period_ts"]):
            best = c
    if best is None:
        return None
    f = lambda x: None if x in (None, "") else float(x)  # noqa: E731
    g = lambda d: (d or {}).get("close", (d or {}).get("close_dollars"))  # noqa: E731
    return f(g(best.get("yes_bid"))), f(g(best.get("yes_ask")))


def no_bid(qba, lo=0.50, hi=0.99):
    if qba is None:
        return None
    yb, ya = qba
    if ya is None or ya <= 0:
        return None
    b = round(1 - ya, 2)
    a = 1.0 if (yb is None or yb <= 0) else round(1 - yb, 2)
    q = round(b + 0.01, 2) if a - b >= 0.02 - EPS else b
    return q if lo - EPS <= q <= hi + EPS else None


def yes_bid(qba, lo=0.01, hi=0.50):
    if qba is None:
        return None
    yb, ya = qba
    if yb is None or yb <= 0:
        return None
    a = 1.0 if (ya is None or ya <= 0) else ya
    q = round(yb + 0.01, 2) if a - yb >= 0.02 - EPS else round(yb, 2)
    return q if lo - EPS <= q <= hi + EPS else None


def rand_side(ticker):
    return "no" if zlib.crc32(f"{ticker}|{L_H}|{K_SD}".encode()) % 2 == 0 else "yes"


def pt_fills(trs, t, end, side, q, nmax=N):
    """run.fills: NO bid q filled by YES-taker prints at yes >= 1 - q + 1c; YES bid by NO-taker prints at yes <= q - 1c.
    trs: [(ts, yes_price, count, taker_side)]. Returns [(ts, n)]."""
    out, got = [], 0.0
    for ts, yp, c, s in sorted(trs):
        if ts <= t + 1 or ts >= end:
            continue
        if side == "no" and not (s == "yes" and yp >= 1 - q + 0.01 - EPS):
            continue
        if side == "yes" and not (s == "no" and yp <= q - 0.01 + EPS):
            continue
        n = min(c, nmax - got)
        if n <= 0:
            break
        out.append((ts, n)); got += n
    return out


def h149_order(series, d, markets, bars):
    """The frozen decision for one expiry, before the quote. Returns a row (action 'pending_quote' with K, ticker,
    cancel) or a row with action 'none' and the drop reason."""
    T = close_ts(d)
    t = T - L_H * 3600
    row = dict(date=d.isoformat(), series=series, event=event_ticker(series, d), t=iso(t), close=iso(T),
               day_class=day_class(d))
    ms = [m for m in markets if m.get("strike_type") == "greater" and m.get("floor_strike") is not None]
    if not ms:
        return dict(row, action="none", reason="no markets")
    dec = decision(bars, t)
    if dec is None:
        return dict(row, action="none", reason="spot gap")
    S0, sd = dec
    strikes = {float(m["floor_strike"]): m for m in ms}
    K = far_strike(strikes, S0, sd)
    row.update(S0=S0, sd=round(sd, 8), K_target=round(S0 * math.exp(K_SD * sd), 4), n_strikes=len(strikes))
    if K is None:
        return dict(row, action="none", reason="no strike")
    cx = cancel_time(bars, t, S0, K, T)
    return dict(row, action="pending_quote", K=K, ticker=strikes[K]["ticker"], cancel_level=round(S0 + 0.5 * (K - S0), 4),
                cancel_ts=iso(cx), cancelled=cx < T)


def h149_price(row, qba):
    q = no_bid(qba)
    row = dict(row, yes_bid=None if qba is None else qba[0], yes_ask=None if qba is None else qba[1])
    if qba is None:
        return dict(row, action="none", reason="no quote")
    if q is None:
        return dict(row, action="none", reason="q outside [0.50, 0.99] or no YES ask", q=None)
    return dict(row, action="place", q=q, size=N, pilot_size=PILOT_SIZE)


def h149_fills(row, trs):
    t, cx = parse_ts(row["t"]), parse_ts(row["cancel_ts"])
    f = pt_fills(trs, t, cx, "no", row["q"])
    f1 = pt_fills(trs, t, cx, "no", row["q"], 1.0)
    sd = rand_side(row["ticker"])
    qba = (row["yes_bid"], row["yes_ask"])
    qr = no_bid(qba) if sd == "no" else yes_bid(qba)
    fr = pt_fills(trs, t, cx, sd, qr) if qr is not None else []
    return dict(row, fills=round(sum(n for _, n in f), 4), fill_prints=len(f), fill_times=[ts for ts, _ in f],
                fills_1ct=round(sum(n for _, n in f1), 4), random_side=sd, random_q=qr,
                random_fills=round(sum(n for _, n in fr), 4))


# ================================================================ L2 cross-check
class L2Order:
    """Back-of-queue model for one H149 NO bid at q, from the recorder's websocket stream (one asset at a time)."""

    def __init__(self, ticker, t, cx, q, pt_times):
        self.tk, self.a, self.cx, self.q, self.k = ticker, t + 1, cx, q, key(q)
        self.book, self.valid = None, False
        self.seen = self.hit = False     # strike present in some asset / in the current asset
        self.joined, self.ahead, self.improved = False, None, None
        self.at, self.thr, self.covered = 0.0, 0.0, 0.0
        self.last_rx = None
        self.checks = {round(x, 3): None for x in pt_times}   # print time -> True/False (None = uncovered)

    def _level(self):
        return (self.book or {}).get(self.k, 0.0)

    def _advance(self, rx):
        if self.valid and self.last_rx is not None:
            lo, hi = max(self.last_rx, self.a), min(rx, self.cx)
            if hi > lo:
                self.covered += hi - lo
        if self.valid and not self.joined and self.a <= rx < self.cx:
            self._join()
        self.last_rx = rx

    def _join(self):
        best = max(self.book) if self.book else None
        self.improved = best is None or self.k > best
        self.ahead = 0.0 if self.improved else self._level()
        self.joined = True

    def _sweep(self, rx):
        if not self.valid:
            return
        for pt in self.checks:
            if pt - 0.5 <= rx <= pt + 2 and self._level() <= EPS:
                self.checks[pt] = True
            elif pt - 0.5 <= rx <= pt + 2 and self.checks[pt] is None:
                self.checks[pt] = False

    def snapshot(self, rx, no_levels):
        self._advance(rx)
        self.book = {key(p): float(s) for p, s in no_levels}
        self.valid = self.seen = self.hit = True
        if not self.joined and self.a <= rx < self.cx:
            self._join()
        self._sweep(rx)

    def delta(self, rx, side, price, d):
        self._advance(rx)
        if not self.valid or side != "no":
            return
        k = key(price)
        v = self.book.get(k, 0.0) + float(d)
        if v > EPS:
            self.book[k] = v
        else:
            self.book.pop(k, None)
        self._sweep(rx)

    def trade(self, rx, ts, yp, n, taker):
        self._advance(rx)
        if not self.valid or not self.joined or not (self.a < ts < self.cx) or taker != "yes":
            return
        if yp >= 1 - self.q + 0.01 - EPS:
            self.thr += n
        elif abs(yp - (1 - self.q)) < 1e-6:
            self.at += n

    def gap(self, rx):
        self._advance(rx)
        self.valid = False

    def end_asset(self):
        self.valid, self.last_rx = False, None

    def result(self):
        conf = [v for v in self.checks.values() if v is not None]
        return dict(recorded=self.seen, joined=self.joined, covered_min=round(self.covered / 60, 1),
                    window_min=round(max(0.0, self.cx - self.a) / 60, 1), queue_ahead=self.ahead, improved=self.improved,
                    at_level=round(self.at, 2), through=round(self.thr, 2),
                    queue_fills=None if not self.joined else round(min(N, self.thr + max(0.0, self.at - (self.ahead or 0))), 2),
                    sweeps_checked=len(conf), sweeps_confirmed=sum(1 for v in conf if v))


def scan_asset(fn, orders):
    """Feed one gzip JSONL asset to the L2Order objects of the tickers it may hold."""
    by = {}
    for o in orders:
        by.setdefault(o.tk, []).append(o)
    needles = [f'"{tk}"' for tk in by]
    with gzip.open(fn, "rt") as f:
        for line in f:
            if '"seq_gap"' in line:
                try:
                    rx = json.loads(line)["rx"] / 1e9
                except (json.JSONDecodeError, KeyError):
                    continue
                for os_ in by.values():
                    for o in os_:
                        o.gap(rx)
                continue
            if not any(n in line for n in needles):
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            rx, m = e["rx"] / 1e9, e["m"]
            msg = m.get("msg") or {}
            for o in by.get(msg.get("market_ticker"), []):
                ty = m.get("type")
                if ty == "orderbook_snapshot":
                    o.snapshot(rx, msg.get("no_dollars_fp", []))
                elif ty == "orderbook_delta":
                    o.delta(rx, msg["side"], msg["price_dollars"], msg["delta_fp"])
                elif ty == "trade":
                    ts = msg.get("ts_ms", rx * 1000) / 1000
                    o.trade(rx, ts, float(msg["yes_price_dollars"]), float(msg["count_fp"]), msg["taker_side"])
    for os_ in by.values():
        for o in os_:
            o.end_asset()


def asset_stamp(name):
    """ladder5pm_l2_YYYYMMDDTHHMM_runid.jsonl.gz -> (end ts, run id)."""
    parts = name.split("_")
    return dt.datetime.strptime(parts[2], "%Y%m%dT%H%M").replace(tzinfo=dt.timezone.utc).timestamp(), parts[3].split(".")[0]


def list_assets():
    rel = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/releases?per_page=100"], check=True,
                                    capture_output=True, text=True).stdout)
    out = []
    for r in rel:
        for pre in L2_TAGS:
            if r["tag_name"].startswith(pre):
                for a in r["assets"]:
                    end, run = asset_stamp(a["name"])
                    out.append(dict(id=a["id"], name=a["name"], size=a["size"], end=end, run=run, kind=pre))
    return out


def download(a, l2_dir):
    fn = os.path.join(l2_dir, a["name"])
    if not os.path.exists(fn) or os.path.getsize(fn) != a["size"]:
        os.makedirs(l2_dir, exist_ok=True)
        with open(fn + ".part", "wb") as f:
            subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream", f"repos/{REPO}/releases/assets/{a['id']}"],
                           check=True, stdout=f)
        os.replace(fn + ".part", fn)
    return fn


def l2_runs_for(row, assets):
    """Recorder runs whose asset may cover [t, cancel]: end > t and end - 6 h < cancel, newest preference per run."""
    t, cx = parse_ts(row["t"]), parse_ts(row["cancel_ts"])
    runs = {}
    for a in assets:
        if a["end"] > t and a["end"] - 6 * 3600 < cx:
            runs.setdefault(a["run"], []).append(a)
    return {r: sorted(v, key=lambda a: L2_TAGS.index(a["kind"])) for r, v in sorted(runs.items(), key=lambda kv: kv[1][0]["end"])}


def run_l2(rows, assets, l2_dir, delete, now):
    """L2 cross-check for every placed H149 row that is not L2-final yet."""
    todo = [r for r in rows if r.get("action") == "place" and not r.get("l2_final")]
    if not todo or assets is None:
        return
    last_end = max((a["end"] for a in assets), default=0)
    ready = [r for r in todo if last_end >= parse_ts(r["cancel_ts"]) or now >= parse_ts(r["close"]) + L2_GIVEUP_S]
    if not ready:
        return
    objs = {r["event"]: L2Order(r["ticker"], parse_ts(r["t"]), parse_ts(r["cancel_ts"]), r["q"], r.get("fill_times", []))
            for r in ready}
    runs = {}
    for r in ready:
        for run, alist in l2_runs_for(r, assets).items():
            runs.setdefault(run, {"assets": alist, "rows": []})["rows"].append(r)
    for run, v in sorted(runs.items(), key=lambda kv: kv[1]["assets"][0]["end"]):
        pending = [objs[r["event"]] for r in v["rows"]]
        for a in v["assets"]:                       # ladder5pm first; cryptoshort only for strikes it lacked
            if not pending:
                break
            fn = download(a, l2_dir)
            for o in pending:
                o.hit = False
            scan_asset(fn, pending)
            if delete:
                os.remove(fn)
            pending = [o for o in pending if not o.hit]
    for r in ready:
        r.update(l2=objs[r["event"]].result(), l2_final=True)


# ================================================================ public data fetchers
def http_json(url, params, tries=5):
    import time
    full = url + "?" + urllib.parse.urlencode(params)
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(full, headers={"User-Agent": "kalshi-recorder-paper-check/0.1"}),
                                        timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 * 2 ** i)
    raise RuntimeError(f"GET {url} failed: {err!r}")


def klines(sym, start_s, end_s):
    out, cur = [], int(start_s * 1000)
    while cur <= end_s * 1000:
        rows = http_json(f"{BINANCE}/api/v3/klines", {"symbol": sym, "interval": "1m", "startTime": cur,
                                                       "endTime": int(end_s * 1000), "limit": 1000})
        if not rows:
            break
        out += [{"t": r[0] / 1000, "h": float(r[2]), "c": float(r[4])} for r in rows]
        cur = rows[-1][0] + 60000
        if len(rows) < 1000:
            break
    ded = {b["t"]: b for b in out}
    return [ded[k] for k in sorted(ded)]


def event_markets(ev):
    return pub_api.paged("/markets", "markets", {"event_ticker": ev, "limit": 1000}, max_pages=5)


def candles_1m(series, ticker, a, b):
    return pub_api.get(f"/series/{series}/markets/{ticker}/candlesticks",
                       {"start_ts": int(a), "end_ts": int(b), "period_interval": 1}).get("candlesticks") or []


def public_trades(ticker, a, b):
    rows = pub_api.paged("/markets/trades", "trades", {"ticker": ticker, "min_ts": int(a), "max_ts": int(b) + 1,
                                                       "limit": 1000}, max_pages=40)
    return [(parse_ts(x["created_time"]), float(x["yes_price_dollars"]), float(x["count_fp"]), x["taker_side"]) for x in rows]


def market_settled(ticker):
    m = pub_api.get(f"/markets/{ticker}")["market"]
    return m.get("result") in ("yes", "no")


# ================================================================ H149 daily driver
def h149_update(st, now, assets, l2_dir, delete, fetch=None):
    """Advance every expiry from H149_FIRST to the last whose close has passed. fetch: injectable data source."""
    fetch = fetch or dict(markets=event_markets, klines=klines, candles=candles_1m, trades=public_trades, settled=market_settled)
    rows = st.setdefault("h149", {})
    d = H149_FIRST
    last = min(H149_LAST, dt.datetime.fromtimestamp(now, ET).date())
    while d <= last:
        T = close_ts(d)
        if now < T + 600:
            break
        for series, sym in COINS.items():
            ev = event_ticker(series, d)
            r = rows.get(ev)
            try:
                if r is None or r.get("action") == "error":
                    t = T - L_H * 3600
                    r = h149_order(series, d, fetch["markets"](ev), fetch["klines"](sym, t - 1445 * 60, T + 60))
                    if r["action"] == "pending_quote":
                        r = h149_price(r, quote(fetch["candles"](series, r["ticker"], t - 1800, t), t))
                    rows[ev] = r
                if r["action"] == "place" and not r.get("settled"):
                    if fetch["settled"](r["ticker"]):
                        r.update(h149_fills(r, fetch["trades"](r["ticker"], parse_ts(r["t"]), parse_ts(r["close"]))),
                                 settled=True)
            except Exception as e:  # noqa: BLE001
                print("h149", ev, "error", repr(e)[:300], flush=True)
                if r is None or r.get("action") in (None, "pending_quote", "error"):
                    rows[ev] = dict(date=d.isoformat(), series=series, event=ev, action="error", reason=repr(e)[:200])
        d += dt.timedelta(days=1)
    run_l2([r for r in rows.values() if r.get("settled")], assets, l2_dir, delete, now)
    return rows


def public_row(r):
    """Strip sealed / bulky fields (no P&L, no settlement result for H149 / H161)."""
    out = {k: v for k, v in r.items() if k != "fill_times" and not any(s in k for s in SEALED)}
    return out


def h149_summary(rows, now):
    rs = sorted(rows.values(), key=lambda r: (r["date"], r["series"]))
    placed = [r for r in rs if r.get("action") == "place"]
    scored = [r for r in placed if r.get("settled")]
    fdates = sorted({r["date"] for r in scored if r.get("fills", 0) > 0})
    by_class = {}
    for c in ("wh", "weekday"):
        cs = [r for r in scored if r["day_class"] == c]
        by_class[c] = dict(orders=len([r for r in placed if r["day_class"] == c]), scored=len(cs),
                           fill_dates=len({r["date"] for r in cs if r.get("fills", 0) > 0}),
                           contracts=round(sum(r.get("fills", 0) for r in cs), 2))
    risk = {}
    for r in placed:
        risk[r["date"]] = risk.get(r["date"], 0.0) + r["q"] * N
    l2 = [r["l2"] for r in placed if r.get("l2_final")]
    rec = [x for x in l2 if x["recorded"]]
    drops = {}
    for r in rs:
        if r.get("action") in ("none", "error"):
            drops[r["reason"]] = drops.get(r["reason"], 0) + 1
    return dict(
        expiries=len({r["date"] for r in rs}), orders_considered=len(rs), orders_placed=len(placed),
        orders_scored=len(scored), awaiting_settlement=len(placed) - len(scored), drops=drops,
        fills_orders=sum(1 for r in scored if r.get("fills", 0) > 0), fill_contracts=round(sum(r.get("fills", 0) for r in scored), 2),
        fills_1ct=round(sum(r.get("fills_1ct", 0) for r in scored), 2), fill_dates=len(fdates), fill_dates_needed=60,
        random_fill_contracts=round(sum(r.get("random_fills", 0) for r in scored), 2),
        q_le_097_orders=sum(1 for r in placed if r["q"] <= 0.97 + EPS),
        at_risk_max_spec=round(max(risk.values(), default=0.0), 2),
        at_risk_max_pilot_size=round(max(risk.values(), default=0.0) * PILOT_SIZE / N, 2),
        cancelled_before_close=sum(1 for r in placed if r.get("cancelled")),
        l2=dict(final=len(l2), recorded=len(rec), share_recorded=None if not l2 else round(len(rec) / len(l2), 3),
                median_queue_ahead=None if not rec else statistics.median([x["queue_ahead"] or 0 for x in rec if x["joined"]] or [0]),
                queue_fill_contracts=round(sum(x["queue_fills"] or 0 for x in rec), 2),
                sweeps_checked=sum(x["sweeps_checked"] for x in rec), sweeps_confirmed=sum(x["sweeps_confirmed"] for x in rec),
                print_fill_contracts_on_recorded=round(sum(r.get("fills", 0) for r in placed if r.get("l2_final") and r["l2"]["recorded"]), 2)),
        h161=dict(classes=by_class, wh_fill_dates_needed=20, wh_dates_in_window=46),
        pnl="sealed until the official evaluation (H149-prosp / H161-prosp: no interim P&L looks)",
        kill="P&L-based kill rules sealed; fill-after-cancel cannot occur under the print-through rule (fills counted only before the cancel)",
        updated=iso(now))


# ================================================================ H149 drift vs the dry runner
def pilot_events(pilot_dir):
    out = []
    d = os.path.join(pilot_dir, "events")
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if fn.endswith(".jsonl"):
            for line in open(os.path.join(d, fn)):
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    out.sort(key=lambda e: e.get("t", 0))
    return out


def h149_drift(rows, evs):
    dec, hit, missed, placed = {}, {}, {}, {}
    for e in evs:
        if e.get("pilot") != "h149":
            continue
        if e["kind"] == "h149_decision" and not e.get("replay"):
            dec.setdefault(e["event"], e)
        elif e["kind"] == "h149_level_hit":
            hit.setdefault(e["event"], e)
        elif e["kind"] == "h149_missed":
            missed.setdefault(e["event"], e)
        elif e["kind"] == "place" and e.get("order_kind") == "entry":
            placed.setdefault(e["event"], e)
    items = []

    def add(ev, what, spec, pilot, note=""):
        items.append(dict(event=ev, item=what, spec=spec, pilot=pilot, note=note))

    for ev, r in sorted(rows.items(), key=lambda kv: (kv[1]["date"], kv[0])):
        p = dec.get(ev)
        if r.get("action") == "error":
            continue
        if p is None:
            add(ev, "missing_decision", r.get("action"), "missed" if ev in missed else "no decision logged",
                (missed.get(ev) or {}).get("reason", ""))
            continue
        sa, pa = r.get("action"), p.get("action")
        if (sa == "place") != (pa == "place"):
            add(ev, "action", f"{sa} ({r.get('reason', '')})".strip(), f"{pa} ({p.get('reason', '')})".strip())
        if r.get("S0") is not None and p.get("S0") is not None and abs(r["S0"] - p["S0"]) > 1e-6 * r["S0"]:
            add(ev, "S0", r["S0"], p["S0"])
        if r.get("sd") is not None and p.get("sd") is not None and abs(r["sd"] - p["sd"]) > 1e-5:
            add(ev, "sd", r["sd"], p["sd"])
        if r.get("K") is not None and p.get("K") is not None and abs(r["K"] - p["K"]) > 1e-6:
            add(ev, "strike", r.get("ticker"), p.get("ticker"))
        if r.get("cancel_level") is not None and p.get("cancel_level") is not None and abs(r["cancel_level"] - p["cancel_level"]) > 0.01:
            add(ev, "cancel_level", r["cancel_level"], p["cancel_level"])
        lag = parse_ts(p["ts"]) - parse_ts(r["t"]) if r.get("t") else 0
        if lag > 60:
            add(ev, "timing", r.get("t"), p["ts"], f"decision {lag:.0f} s after 13:00 ET (spec rests from t + 1 s)")
        if pa == "place" or sa == "place":
            if p.get("quote_source") and "candle" not in p["quote_source"]:
                note = "same prices" if (p.get("yes_bid"), p.get("yes_ask")) == (r.get("yes_bid"), r.get("yes_ask")) else "prices differ"
                add(ev, "quote_source", f"1m candle at t: {r.get('yes_bid')}/{r.get('yes_ask')}",
                    f"{p['quote_source']}: {p.get('yes_bid')}/{p.get('yes_ask')}", note)
            if r.get("q") is not None and p.get("q") is not None and abs(r["q"] - p["q"]) > 1e-6:
                add(ev, "price", r["q"], p["q"])
            if sa == "place" and pa == "place":
                pz = (placed.get(ev) or {}).get("count", p.get("size"))
                if pz is not None and abs(float(pz) - PILOT_SIZE) > 1e-6:
                    add(ev, "size", N, pz, "differs from the pilot proposal's 2 too")
                else:
                    add(ev, "size_known", N, pz, "pilot_proposal.md: 2 contracts; the prospective spec scores 10")
        if sa == "place" and pa == "place":
            sx, ph = (parse_ts(r["cancel_ts"]) if r.get("cancelled") else None), hit.get(ev)
            pt = parse_ts(ph["t"]) if ph else None
            if (sx is None) != (pt is None):
                add(ev, "cancel_time", r.get("cancel_ts") if sx else "rests to close", iso(pt) if pt else "no level hit logged")
            elif sx is not None and abs(sx - pt) > 60:
                add(ev, "cancel_time", r["cancel_ts"], iso(pt), f"{pt - sx:+.0f} s")
    return items


# ================================================================ H146 drift vs prospective_spec.md
def spec_bids(fair):
    y = math.floor((fair - H146_OFFSET) * 100 + 1e-9) / 100
    n = math.floor((1 - fair - H146_OFFSET) * 100 + 1e-9) / 100
    return {"yes": y if y >= H146_MIN - EPS else None, "no": n if n >= H146_MIN - EPS else None}


def h146_drift(evs):
    resting, quotes = {}, []
    c = dict(quotes=0, fair_mismatch=0, few_mids=0, spec_bids=0, missing_cross=0,
             missing_other=0, stale_price=0, extra=0, size_not_1=0, inside_3d=0, max_bids_per_event=0,
             skipped_shard_max=0, skipped_book_max=0, not_placed_cap_max=0, late_quotes=0, duplicate_quotes=0, missing_hours=0, veto_unavailable=0,
             # approved deviations (H146_APPROVED): reported, not drift
             approved_veto=0, approved_cap=0, approved_cap_per_hour_mean=None, approved_cap_per_hour_max=0,
             approved_half_size=0, approved_quote_gap_rows=0, approved_quote_gap_differ=0, approved_quote_gap_mean_c=None,
             approved_quote_gap_max_c=0.0, approved_quote_gap_bid_changes=0)
    cap_per_hour, gaps = [], []
    by_day = {}                                      # UTC day of the quoted hour -> quotes / late / duplicate
    examples = {}
    worst_event = None

    def ex(k, v):
        examples.setdefault(k, [])
        if len(examples[k]) < 5:
            examples[k].append(v)

    sizes_seen = set()
    for e in evs:
        if e.get("pilot") != "h146" or e.get("mode") not in ("dry", None):
            continue
        k = e["kind"]
        if k == "h146_veto_unavailable":
            c["veto_unavailable"] += 1
        elif k == "place" and e.get("order_kind") == "entry":
            resting[e["order_id"]] = e
            if abs(float(e["count"]) - 0.5) < 1e-9 and float(e["price"]) > H146_HALF_ABOVE + EPS:
                c["approved_half_size"] += 1
            elif abs(float(e["count"]) - 1.0) > 1e-9:
                c["size_not_1"] += 1
                if (e["count"], e["price"]) not in sizes_seen:
                    sizes_seen.add((e["count"], e["price"]))
                    ex("size_not_1", f"{e['ticker']} {e['side']} @ {e['price']} x {e['count']}")
        elif k == "cancel" and e.get("order_kind") == "entry":
            resting.pop(e["order_id"], None)
        elif k == "h146_quote":
            c["quotes"] += 1
            H = parse_ts(e["hour"])
            day = by_day.setdefault(e["hour"][:10], dict(quotes=0, late=0, duplicate=0))
            day["quotes"] += 1
            if H in quotes:                          # hour already quoted (runner hand-over before 2026-12-31)
                c["duplicate_quotes"] += 1; day["duplicate"] += 1
                ex("duplicate_quotes", f"{e['hour']} quoted again at {e['ts']}")
            quotes.append(H)
            if parse_ts(e["ts"]) - H > 600:
                c["late_quotes"] += 1; day["late"] += 1; ex("late_quotes", f"{e['hour']} quoted at {e['ts']}")
            sk = e.get("skipped") or {}
            c["skipped_shard_max"] = max(c["skipped_shard_max"], sk.get("shard", 0))
            c["skipped_book_max"] = max(c["skipped_book_max"], sk.get("book", 0))
            c["not_placed_cap_max"] = max(c["not_placed_cap_max"], e.get("not_placed_cap", 0) or 0)
            have = {}
            for o in resting.values():
                have.setdefault((o["ticker"], o["side"]), []).append(o)
            per_ev = {}
            for o in resting.values():
                per_ev[o["event"]] = per_ev.get(o["event"], 0) + 1
            if per_ev:
                ev_, nmax = max(per_ev.items(), key=lambda kv: kv[1])
                if nmax > c["max_bids_per_event"]:
                    c["max_bids_per_event"], worst_event = nmax, f"{ev_} at {e['hour']}"
            rows = {m["ticker"]: m for m in e.get("markets") or []}
            n_cap_hour = 0
            for tk, m in rows.items():
                live = (m.get("mids") or [None])[-1]
                if m.get("candle_mid_h") is not None and live is not None:
                    c["approved_quote_gap_rows"] += 1
                    g = abs(live - m["candle_mid_h"]) * 100
                    gaps.append(g)
                    c["approved_quote_gap_max_c"] = max(c["approved_quote_gap_max_c"], round(g, 2))
                    if g > 0.05:
                        c["approved_quote_gap_differ"] += 1
                    if m.get("fair_candle") is not None:
                        a, b = spec_bids(m["fair"]), spec_bids(m["fair_candle"])
                        n_ch = sum(1 for sd in a if a[sd] != b[sd])
                        c["approved_quote_gap_bid_changes"] += n_ch
                        if n_ch:
                            ex("approved_quote_gap", f"{tk} {e['hour']} live mid {live} candle mid {m['candle_mid_h']}: "
                               f"bids {a} vs {b}")
                mids = [x for x in (m.get("mids") or []) if x is not None]
                if len(mids) < 3:
                    c["few_mids"] += 1
                elif abs(statistics.median(mids) - m["fair"]) > 1e-3:
                    c["fair_mismatch"] += 1; ex("fair_mismatch", f"{tk} {e['hour']} fair {m['fair']} vs median {statistics.median(mids):.4f}")
                if len(m.get("mids") or []) != 6:
                    ex("mids_not_6", f"{tk} {e['hour']} {len(m.get('mids') or [])} mids")
                sb = spec_bids(m["fair"])
                for side, px in sb.items():
                    if px is None:
                        continue
                    c["spec_bids"] += 1
                    got = have.get((tk, side))
                    note = str((m.get("bids") or {}).get(side, ""))
                    if not got:
                        # the runner notes "not placed: $5.00 cap" since 2026-12-28; older logs: any cap miss that hour
                        kind = ("approved_veto" if "vetoed" in note else "missing_cross" if "cross" in note
                                else "approved_cap" if ("cap" in note if "cap_order" in e else e.get("not_placed_cap"))
                                else "missing_other")
                        n_cap_hour += kind == "approved_cap"
                        c[kind] += 1
                        ex(kind, f"{tk} {side} spec {px:.2f} ({note}) {e['hour']}")
                    elif all(abs(o["price"] - px) > 1e-6 for o in got):
                        c["stale_price"] += 1
                        ex("stale_price", f"{tk} {side} spec {px:.2f} resting {got[0]['price']:.2f} {e['hour']}")
                    if got and m.get("days") is not None and m["days"] < H146_DAYS:
                        c["inside_3d"] += 1
            cap_per_hour.append(n_cap_hour)
            for (tk, side), os_ in have.items():
                m = rows.get(tk)
                if m is None or spec_bids(m["fair"]).get(side) is None:
                    c["extra"] += 1; ex("extra", f"{tk} {side} @ {os_[0]['price']} {e['hour']}")
    if quotes:
        hrs = {int(h // 3600) for h in quotes}
        c["missing_hours"] = (max(hrs) - min(hrs) + 1) - len(hrs)
    if cap_per_hour:
        c["approved_cap_per_hour_mean"] = round(statistics.mean(cap_per_hour), 2)
        c["approved_cap_per_hour_max"] = max(cap_per_hour)
    if gaps:
        c["approved_quote_gap_mean_c"] = round(statistics.mean(gaps), 3)
    c["worst_event"] = worst_event
    c["quote_timing_by_day"] = {d: by_day[d] for d in sorted(by_day)}
    return c, examples


def h146_runway(now, fetch=None):
    fetch = fetch or (lambda s: pub_api.paged("/markets", "markets", {"series_ticker": s, "status": "open", "limit": 1000}, max_pages=10))
    out = dict(by_series={}, eligible_shard0=0, eligible_other_shards=0, eligible_not_in_pilot_series=0, last_shard0_eligible=None,
               eligible_by_shard={}, eligible_paper_shards=0, last_paper_eligible=None)
    last0 = lastp = None
    for s in H146_SERIES:
        try:
            ms = fetch(s)
        except Exception as e:  # noqa: BLE001
            out["by_series"][s] = dict(error=repr(e)[:120]); continue
        row = dict(open=len(ms), eligible=0, eligible_shard0=0, last_eligible=None,
                   shards=sorted({m.get("exchange_index") for m in ms}, key=str))
        for m in ms:
            ct = parse_ts(m.get("close_time"))
            if ct is None or ct - now < H146_DAYS * 86400:
                continue
            row["eligible"] += 1
            row["last_eligible"] = max(row["last_eligible"] or "", iso(ct - H146_DAYS * 86400))
            sh = 0 if m.get("exchange_index") is None else m.get("exchange_index")
            if s in PILOT_H146_SERIES:
                out["eligible_by_shard"][str(sh)] = out["eligible_by_shard"].get(str(sh), 0) + 1
                if sh in H146_PAPER_SHARDS:
                    out["eligible_paper_shards"] += 1
                    lastp = max(lastp or 0, ct - H146_DAYS * 86400)
            if m.get("exchange_index") in (0, None):
                row["eligible_shard0"] += 1
                if s in PILOT_H146_SERIES:
                    out["eligible_shard0"] += 1
                    last0 = max(last0 or 0, ct - H146_DAYS * 86400)
            elif s in PILOT_H146_SERIES:
                out["eligible_other_shards"] += 1
            if s not in PILOT_H146_SERIES:
                out["eligible_not_in_pilot_series"] += 1
        out["by_series"][s] = row
    out["last_shard0_eligible"] = iso(last0)
    out["last_paper_eligible"] = iso(lastp)
    return out


def shadow_summary(shadow_dir, now):
    fn = os.path.join(shadow_dir or "", "summary.json")
    if not shadow_dir or not os.path.exists(fn):
        return dict(available=False)
    s = json.load(open(fn))
    upd = parse_ts(s.get("updated"))
    per = s.get("per_day") or {}
    return dict(available=True, updated=s.get("updated"), processed_through=s.get("processed_through"),
                stale=upd is None or now - upd > SHADOW_STALE_S, fills=s.get("fills"), contracts=s.get("contracts"),
                trips=s.get("trips"), trips_needed=40, realized=s.get("realized"), c_per_ct=s.get("c_per_ct"),
                ci90=s.get("ci90"), events=s.get("events"), open_positions=len(s.get("open_positions") or {}),
                resting=s.get("resting"), kill=s.get("kill"), queue=s.get("queue"),
                max_at_risk=max((d.get("max_at_risk") or 0 for d in per.values()), default=None),
                coverage={d: v.get("coverage") for d, v in per.items()},
                eligible_last_day=(per[max(per)].get("eligible_min"), per[max(per)].get("eligible_max")) if per else None)


def pilot_status(pilot_dir):
    """Latest dry runner status per pilot (its own kill rules / at-risk) from pilot-data summary/*.json."""
    d = os.path.join(pilot_dir, "summary")
    fs = sorted(f for f in os.listdir(d) if f[:4].isdigit() and f.endswith(".json")) if os.path.isdir(d) else []
    if not fs:
        return {}
    s = json.load(open(os.path.join(d, fs[-1])))
    out = {}
    for p in ("h149", "h146"):
        b = s.get(p) or (s.get("status") or {}).get(p) or {}
        out[p] = {k: b.get(k) for k in ("kill", "at_risk", "cap", "filled_orders", "fills", "rules", "live_start") if k in b}
    out["mode"] = s.get("mode")
    out["file"] = fs[-1]
    return out


# ================================================================ output
def write_md(row, drift149, path):
    h, h146 = row["h149"], row["h146"]
    sh, dr, rw = h146["shadow"], h146["drift"], h146["runway"]
    L = [f"# Daily paper check ({row['day']} UTC; monitoring, not a trial)\n",
         f"Updated {row['updated']}. Spec: kalshi-edge strategies/paper_check/spec.md. Official verdicts: H146-prosp "
         "2027-03-31, H149-prosp 2027-04-30, H161-prosp 2027-05-01.\n",
         "## H149 far-OTM 5pm maker NO (frozen prospective rule, 10 ct)\n",
         f"- Expiries {h['expiries']}; orders placed {h['orders_placed']} of {h['orders_considered']} (drops {h['drops']}); "
         f"scored {h['orders_scored']}, awaiting settlement {h['awaiting_settlement']}",
         f"- Print-through fills: **{h['fills_orders']} orders, {h['fill_contracts']} ct** (1-ct variant {h['fills_1ct']}); "
         f"fill-dates **{h['fill_dates']} / 60**; random-side control fills {h['random_fill_contracts']} ct",
         f"- Cancelled before the close {h['cancelled_before_close']}; orders with q <= 0.97: {h['q_le_097_orders']}",
         f"- At risk (max per day): ${h['at_risk_max_spec']} at 10 ct, ${h['at_risk_max_pilot_size']} at the pilot's 2 ct",
         f"- L2 cross-check: {h['l2']}",
         f"- H161 (W/H vs weekday, counts only): {h['h161']['classes']}; W/H fill-dates needed 20",
         f"- P&L: {h['pnl']}", f"- Kill: {h['kill']}",
         f"- Dry runner (pilot-data {row['pilot'].get('file')}): {row['pilot'].get('h149')}\n",
         "### H149 rule drift (spec vs dry runner)\n"]
    if drift149:
        L += ["| event | item | spec | dry runner | note |", "|---|---|---|---|---|"]
        L += [f"| {d['event']} | {d['item']} | {d['spec']} | {d['pilot']} | {d['note']} |" for d in drift149]
    else:
        L.append("none")
    L += ["\n## H146 dump catcher\n",
          f"- Paper shadow (data-h146-shadow, updated {sh.get('updated')}, L2 through {sh.get('processed_through')}"
          f"{', STALE' if sh.get('stale') else ''}): fills {sh.get('fills')}, closed trips {sh.get('trips')} / 40, "
          f"realized ${sh.get('realized')}, {sh.get('c_per_ct')} c/ct (90% CI {sh.get('ci90')}), open {sh.get('open_positions')}, "
          f"resting {sh.get('resting')}, max at risk ${sh.get('max_at_risk')}, paper kill {sh.get('kill')}, queue {sh.get('queue')}",
          f"- L2 coverage by day: {sh.get('coverage')}",
          f"- Dry runner: {row['pilot'].get('h146')}",
          f"- Eligible universe (public /markets, >= 3 d to close, runner's series): by shard "
          f"{rw.get('eligible_by_shard')}; on the paper shards {list(H146_PAPER_SHARDS)} {rw.get('eligible_paper_shards')} "
          f"(shard 0 {rw.get('eligible_shard0')}, other shards {rw.get('eligible_other_shards')}), spec-only series "
          f"{rw.get('eligible_not_in_pilot_series')}; last paper-shard market eligible until **{rw.get('last_paper_eligible')}** "
          f"(shard 0: {rw.get('last_shard0_eligible')})",
          f"- Runner's last quote: universe {h146.get('last_quote', {}).get('n_universe')}, eligible "
          f"{h146.get('last_quote', {}).get('n_eligible')} (by shard {h146.get('last_quote', {}).get('eligible_by_shard')}), skipped {h146.get('last_quote', {}).get('skipped')}\n",
          "### H146 rule drift (prospective_spec vs dry runner, cumulative over hourly quotes)\n",
          "| item | count |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in dr["counts"].items() if not k.startswith("approved_") and k != "quote_timing_by_day"]
    tb = dr["counts"].get("quote_timing_by_day") or {}
    if tb:
        L += ["\nHourly quotes by UTC day (late = > 10 min after the hour; duplicate = hour already quoted; the hand-over "
              "fix of 2026-12-31 should take both to 0):\n", "| day | quotes | late | duplicate |", "|---|---|---|---|"]
        L += [f"| {d} | {v['quotes']} | {v['late']} | {v['duplicate']} |" for d, v in list(tb.items())[-10:]]
    L += ["\n### H146 approved deviations (owner-approved pilot proposal; reported, not drift)\n",
          "| item | count |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in dr["counts"].items() if k.startswith("approved_")]
    L += [f"- {k}: {v}" for k, v in H146_APPROVED.items()]
    L.append("\nExamples:\n")
    L += [f"- {k}: {v}" for k, v in dr["examples"].items()]
    open(path, "w").write("\n".join(L) + "\n")


def upsert_daily(path, row):
    """One row per UTC day: a re-run on the same day replaces that day's row (idempotent)."""
    rows = []
    if os.path.exists(path):
        rows = [json.loads(x) for x in open(path) if x.strip()]
    rows = [r for r in rows if r.get("day") != row["day"]] + [row]
    with open(path + ".tmp", "w") as f:
        for r in sorted(rows, key=lambda r: r["day"]):
            f.write(json.dumps(r, separators=(",", ":"), default=str) + "\n")
    os.replace(path + ".tmp", path)


def assert_sealed(obj, where="h149"):
    """Fail loudly if a sealed field would be written for H149 / H161."""
    s = json.dumps(obj)
    for bad in ('"result"', '"pnl_', '"realized"', '"losing', '"c_per_ct"', '"settle_value'):
        if bad in s:
            raise AssertionError(f"sealed field {bad} in {where} output")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", required=True, help="pilot-data checkout (read only)")
    ap.add_argument("--shadow", default=None, help="data-h146-shadow h146_shadow/ dir (read only)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--l2", required=True)
    ap.add_argument("--fetch", action="store_true", help="list / download L2 release assets with gh api")
    ap.add_argument("--delete", action="store_true")
    ap.add_argument("--no-runway", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    os.makedirs(a.out, exist_ok=True)
    sp = os.path.join(a.out, "state.json")
    st = json.load(open(sp)) if os.path.exists(sp) else {}
    assets = list_assets() if a.fetch else None
    rows = h149_update(st, now, assets, a.l2, a.delete)
    evs = pilot_events(a.pilot)
    d149 = h149_drift(rows, evs)
    counts, examples = h146_drift(evs)
    lastq = next((e for e in reversed(evs) if e.get("kind") == "h146_quote"), {})
    h149 = h149_summary(rows, now)
    pub_rows = [public_row(r) for r in sorted(rows.values(), key=lambda r: (r["date"], r["series"]))]
    assert_sealed(h149, "h149 summary"); assert_sealed(pub_rows, "h149 orders")
    row = dict(day=iso(now)[:10], updated=iso(now), h149=h149,
               h146=dict(shadow=shadow_summary(a.shadow, now), drift=dict(counts=counts, examples=examples),
                         runway={} if a.no_runway else h146_runway(now),
                         last_quote={k: lastq.get(k) for k in ("hour", "n_universe", "n_eligible", "eligible_by_shard", "skipped", "not_placed_cap")}),
               pilot=pilot_status(a.pilot),
               drift_h149_counts={k: sum(1 for d in d149 if d["item"] == k) for k in sorted({d["item"] for d in d149})})
    upsert_daily(os.path.join(a.out, "daily.jsonl"), row)
    json.dump(pub_rows, open(os.path.join(a.out, "h149_orders.json"), "w"), indent=1, default=str)
    json.dump(dict(updated=iso(now), h149=d149, h146=dict(counts=counts, examples=examples)),
              open(os.path.join(a.out, "drift.json"), "w"), indent=1, default=str)
    write_md(row, d149, os.path.join(a.out, "latest.md"))
    json.dump(st, open(sp + ".tmp", "w"), separators=(",", ":"), default=str)
    os.replace(sp + ".tmp", sp)
    print(open(os.path.join(a.out, "latest.md")).read())


if __name__ == "__main__":
    main()
