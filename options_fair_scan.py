"""H154 prospective scanner (read-only, unauthenticated, never places orders).

Every snapshot: for each open KXBTCD/KXETHD event closing at 17:00 ET (today's and, once listed, tomorrow's), log every
strike's Kalshi yes_bid/yes_ask (with sizes when the API gives them) next to an options-implied fair P(S_T > K) from
Deribit's public option chain (get_book_summary_by_currency, mark_iv per instrument, no key).

Fair: per Deribit expiry (08:00 UTC), total variance w(k) = mark_iv^2 * tau on OTM strikes, linear in k = log(K/F)
(flat beyond the quoted range), F = the expiry's underlying_price. For the Kalshi close T, w is interpolated linearly in
calendar time between the bracketing expiries at fixed k (if T precedes the first live expiry: from 0 at now). P is the
call-spread slope -dC/dK (central difference, h = 0.1% K) under Black-76 with r = 0, so the smile's skew is included;
`fair_flat` is N(d2) with the interpolated at-the-money variance (no smile), for comparison.

Usage: python options_fair_scan.py OUT_DIR [--loop SECONDS --every 600]
Appends to OUT_DIR/options_fair/YYYY-MM-DD.csv (UTC date of the snapshot)."""
import csv, math, os, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import requests

KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
DERIBIT = "https://www.deribit.com/api/v2/public"
ET = ZoneInfo("America/New_York")
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
COINS = {"KXBTCD": "BTC", "KXETHD": "ETH"}
YR = 365.0 * 86400
COLS = ["ts_utc", "series", "event", "ticker", "strike", "hours_to_close", "yes_bid", "yes_ask", "yes_bid_size",
        "yes_ask_size", "last_price", "volume", "volume_24h", "open_interest", "fair", "fair_flat", "F", "deribit_index",
        "exp1", "exp2", "w_frac", "atm_iv_interp", "n_strikes_e1", "n_strikes_e2"]
S = requests.Session(); S.headers["User-Agent"] = "research-client"


def get(url, **p):
    for a in range(5):
        try:
            r = S.get(url, params=p, timeout=30)
            if r.status_code == 429: time.sleep(2 + 2 * a); continue
            r.raise_for_status(); return r.json()
        except Exception as e:
            if a == 4: raise
            time.sleep(2 ** a)


def ncdf(x): return 0.5 * math.erfc(-x / math.sqrt(2))


def call(F, K, w):
    if w <= 1e-12: return max(F - K, 0.0)
    s = math.sqrt(w); d1 = (math.log(F / K) + w / 2) / s
    return F * ncdf(d1) - K * ncdf(d1 - s)


def chain(cur, now):
    """{expiry_ts: (F, [(k, w)...] sorted)} from OTM marks."""
    rows = get(f"{DERIBIT}/get_book_summary_by_currency", currency=cur, kind="option")["result"]
    by = {}
    for r in rows:
        try:
            _, d, K, cp = r["instrument_name"].split("-")
            e = datetime.strptime(d, "%d%b%y").replace(hour=8, tzinfo=timezone.utc).timestamp()
            K = float(K); F = float(r["underlying_price"]); iv = float(r["mark_iv"]) / 100
        except Exception:
            continue
        tau = (e - now) / YR
        if tau <= 0 or tau > 10 / 365 or iv <= 0: continue
        k = math.log(K / F)
        if (cp == "C" and k < 0) or (cp == "P" and k >= 0): continue
        by.setdefault(e, [F, []])[1].append((k, iv * iv * tau))
    return {e: (F, sorted(v)) for e, (F, v) in by.items() if len(v) >= 3}


def w_at(pts, k):
    if k <= pts[0][0]: return pts[0][1]
    if k >= pts[-1][0]: return pts[-1][1]
    for (k0, w0), (k1, w1) in zip(pts, pts[1:]):
        if k0 <= k <= k1: return w0 + (w1 - w0) * (k - k0) / (k1 - k0)


def fair_fn(ch, now, T):
    exps = sorted(ch)
    later = [e for e in exps if e >= T]
    if not later: return None
    e2 = later[0]; earlier = [e for e in exps if e < T]
    e1 = earlier[-1] if earlier else None
    F2, p2 = ch[e2]
    t1 = e1 if e1 else now
    f = (T - t1) / (e2 - t1)
    F = F2   # forward to e2 ~ forward to T over <= 1 day (basis negligible)

    def w(k):
        w2 = w_at(p2, k); w1 = w_at(ch[e1][1], k) if e1 else 0.0
        return max(w1 + (w2 - w1) * f, 1e-10)

    def P(K):
        h = 0.001 * K
        return min(1.0, max(0.0, -(call(F, K + h, w(math.log((K + h) / F))) - call(F, K - h, w(math.log((K - h) / F)))) / (2 * h)))

    def Pflat(K):
        wa = w(0.0); s = math.sqrt(wa)
        return ncdf((math.log(F / K) - wa / 2) / s)

    meta = dict(F=F, exp1=datetime.fromtimestamp(e1, timezone.utc).strftime("%Y-%m-%dT%H") if e1 else "now",
                exp2=datetime.fromtimestamp(e2, timezone.utc).strftime("%Y-%m-%dT%H"), w_frac=round(f, 4),
                atm_iv_interp=round(math.sqrt(w(0.0) / max((T - now) / YR, 1e-9)), 4),
                n_strikes_e1=len(ch[e1][1]) if e1 else 0, n_strikes_e2=len(p2))
    return P, Pflat, meta


def fnum(m, *keys):
    for k in keys:
        v = m.get(k)
        if v not in (None, ""):
            try: return float(v)
            except ValueError: pass
    return ""


def snapshot(out_dir):
    now = time.time(); nowdt = datetime.now(timezone.utc)
    rows = []
    d0 = nowdt.astimezone(ET).date()
    for series, cur in COINS.items():
        try:
            ch = chain(cur, now); idx = get(f"{DERIBIT}/get_index_price", index_name=f"{cur.lower()}_usd")["result"]["index_price"]
        except Exception as e:
            print("deribit fail", cur, e, flush=True); continue
        for dd in (d0, d0 + timedelta(days=1)):
            T = datetime(dd.year, dd.month, dd.day, 17, tzinfo=ET).timestamp()
            if T <= now: continue
            ev = f"{series}-{dd:%y}{MON[dd.month - 1]}{dd:%d}17"
            ms = (get(f"{KALSHI}/markets", event_ticker=ev, limit=200) or {}).get("markets") or []
            ms = [m for m in ms if m.get("strike_type") == "greater" and m.get("status") in ("active", "open")]
            if not ms: continue
            ff = fair_fn(ch, now, T)
            for m in sorted(ms, key=lambda m: float(m.get("floor_strike") or 0)):
                K = float(m["floor_strike"])
                r = dict(ts_utc=nowdt.strftime("%Y-%m-%dT%H:%M:%SZ"), series=series, event=ev, ticker=m["ticker"], strike=K,
                         hours_to_close=round((T - now) / 3600, 3),
                         yes_bid=fnum(m, "yes_bid_dollars", "yes_bid"), yes_ask=fnum(m, "yes_ask_dollars", "yes_ask"),
                         yes_bid_size=fnum(m, "yes_bid_size_fp", "yes_bid_size"), yes_ask_size=fnum(m, "yes_ask_size_fp", "yes_ask_size"),
                         last_price=fnum(m, "last_price_dollars", "last_price"), volume=fnum(m, "volume_fp", "volume"),
                         volume_24h=fnum(m, "volume_24h_fp", "volume_24h"), open_interest=fnum(m, "open_interest_fp", "open_interest"),
                         deribit_index=idx)
                if ff:
                    P, Pf, meta = ff
                    r.update(fair=round(P(K), 5), fair_flat=round(Pf(K), 5), **meta)
                rows.append(r)
    if rows:
        os.makedirs(f"{out_dir}/options_fair", exist_ok=True)
        fn = f"{out_dir}/options_fair/{nowdt:%Y-%m-%d}.csv"; new = not os.path.exists(fn)
        with open(fn, "a", newline="") as f:
            w = csv.DictWriter(f, COLS, extrasaction="ignore")
            if new: w.writeheader()
            w.writerows(rows)
    print(nowdt.strftime("%H:%M:%S"), len(rows), "rows", flush=True)
    return len(rows)


if __name__ == "__main__":
    out = sys.argv[1]
    if "--loop" in sys.argv:
        dur = float(sys.argv[sys.argv.index("--loop") + 1]); every = float(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 600
        end = time.time() + dur; hook = os.environ.get("SNAPSHOT_HOOK")
        while time.time() < end:
            try: snapshot(out)
            except Exception as e: print("snapshot failed", e, flush=True)
            if hook: os.system(hook)
            nxt = (time.time() // every + 1) * every
            if nxt >= end: break
            time.sleep(max(0, nxt - time.time()))
    else:
        snapshot(out)
