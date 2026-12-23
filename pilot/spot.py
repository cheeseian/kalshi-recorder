"""Spot and vol inputs, plus the H124 driftless GBM models (ported from kalshi-edge strategies/H124_crypto_barrier/model.py
with math.erf instead of scipy).

Spot: Binance 1-minute klines. api.binance.com answers 451 to US IPs (GitHub-hosted runners are in the US), so the
pilot reads the same klines from Binance's public market-data mirror data-api.binance.vision (identical /api/v3/klines
payload, no key). Vol for the H146 veto: Deribit DVOL (public get_volatility_index_data, hourly closes).
"""
import math
import os
import time

import requests

BINANCE = os.environ.get("PILOT_BINANCE_BASE", "https://data-api.binance.vision")
DERIBIT = "https://www.deribit.com/api/v2/public/get_volatility_index_data"
YEAR = 365.0 * 86400


def _get(session, url, params):
    last = None
    for attempt in range(5):
        try:
            r = session.get(url, params=params, timeout=15)
            if r.status_code == 200:
                return r.json()
            last = RuntimeError(f"{url} {r.status_code} {r.text[:200]}")
        except (requests.ConnectionError, requests.Timeout) as e:
            last = e
        time.sleep(0.5 * 2 ** attempt)
    raise last


class Spot:
    def __init__(self, session=None):
        self.s = session or requests.Session()

    def klines(self, symbol, start_ms, end_ms):
        """1m bars with open time in [start_ms, end_ms], as dicts {t (open, s), o, h, l, c}, oldest first."""
        out, cur = [], int(start_ms)
        while cur <= end_ms:
            rows = _get(self.s, f"{BINANCE}/api/v3/klines",
                        {"symbol": symbol, "interval": "1m", "startTime": cur, "endTime": int(end_ms), "limit": 1000})
            if not rows:
                break
            for r in rows:
                out.append({"t": r[0] / 1000, "o": float(r[1]), "h": float(r[2]), "l": float(r[3]), "c": float(r[4])})
            cur = rows[-1][0] + 60000
            if len(rows) < 1000:
                break
        seen, ded = set(), []
        for b in out:
            if b["t"] not in seen:
                seen.add(b["t"]); ded.append(b)
        return ded

    def last_close(self, symbol):
        rows = _get(self.s, f"{BINANCE}/api/v3/klines", {"symbol": symbol, "interval": "1m", "limit": 2})
        done = [r for r in rows if r[6] / 1000 < time.time()]
        r = (done or rows)[-1]
        return float(r[4])

    def dvol(self, coin):
        """Latest completed hourly DVOL close as a decimal vol (0.55 = 55%), or None."""
        now = int(time.time() * 1000)
        d = _get(self.s, DERIBIT, {"currency": coin, "start_timestamp": now - 8 * 3600 * 1000, "end_timestamp": now,
                                   "resolution": 3600})
        rows = [r for r in (d.get("result") or {}).get("data") or [] if r[0] + 3600 * 1000 <= now]
        return rows[-1][4] / 100.0 if rows else None


# ---- H149 decision math (spec.md rule, frozen) ----
def h149_inputs(bars, t_s):
    """bars: 1m klines. S0 = close of the last bar ending at or before t; sd_4h = sqrt(mean r^2 of the 1,440 1m log
    returns ending there) x sqrt(240). Returns (S0, sd, last_bar_end) or None when there is a gap."""
    done = [b for b in bars if b["t"] + 60 <= t_s + 1e-9]
    if len(done) < 1441:
        return None
    w = done[-1441:]
    if w[-1]["t"] + 60 < t_s - 120 or w[0]["t"] + 60 < t_s - 1441 * 60 - 120:
        return None
    if w[-1]["t"] - w[0]["t"] > 1440 * 60 + 120:      # missing bars inside the window
        return None
    r = [math.log(w[i]["c"] / w[i - 1]["c"]) for i in range(1, len(w))]
    sd = math.sqrt(sum(x * x for x in r) / len(r)) * math.sqrt(240)
    return w[-1]["c"], sd, w[-1]["t"] + 60


def far_strike(strikes, S0, sd, k=1.5):
    kst = S0 * math.exp(k * sd)
    c = sorted(s for s in strikes if s >= kst)
    return c[0] if c else None


def no_bid_price(yes_bid, yes_ask, lo=0.50, hi=0.99):
    """q = 1 - yes_ask (+1c when the spread, NO ask - NO bid, is >= 2c; a missing YES bid means NO ask = 1)."""
    if yes_ask is None or yes_ask <= 0:
        return None
    b = round(1 - yes_ask, 2)
    a = 1.0 if (yes_bid is None or yes_bid <= 0) else round(1 - yes_bid, 2)
    q = round(b + 0.01, 2) if a - b >= 0.02 - 1e-9 else b
    return q if lo - 1e-9 <= q <= hi + 1e-9 else None


# ---- H124 models (veto only for H146) ----
def _N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def p_touch(S, K, sigma, tau, up):
    if (up and K <= S) or (not up and K >= S):
        return 1.0
    s = sigma * math.sqrt(max(tau, 1e-12)); nu = -0.5 * sigma ** 2
    b = math.log(K / S) if up else math.log(S / K)
    if up:
        p = _N((-b + nu * tau) / s) + math.exp(max(-700, min(700, 2 * nu * b / sigma ** 2))) * _N((-b - nu * tau) / s)
    else:
        p = _N((-b - nu * tau) / s) + math.exp(max(-700, min(700, -2 * nu * b / sigma ** 2))) * _N((-b + nu * tau) / s)
    return min(1.0, max(0.0, p))


def p_above(S, K, sigma, tau):
    s = sigma * math.sqrt(max(tau, 1e-12))
    return _N((math.log(S / K) - 0.5 * sigma ** 2 * tau) / s)
