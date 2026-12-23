"""Kalshi trade-api v2 client for the live micro pilots (H149, H146). Separate from the recorder's read-only client.

Credentials: KALSHI_PILOT_KEY_ID + KALSHI_PILOT_PRIVATE_KEY (PEM text) only. The recorder's KALSHI_API_KEY_ID /
KALSHI_PRIVATE_KEY are never read here. Order formats follow kalshi_bot/client.py (V2 quotes every order on the YES
book: buying NO at p is an `ask` at 1 - p; selling NO is a `bid` at 1 - p).

Writes (place / cancel) go through `Trader` in core.py, which refuses them in dry-run mode and enforces the prefixes.
"""
import base64
import os
import time
import uuid
from urllib.parse import urlparse

import requests

DEFAULT_BASE = "https://api.elections.kalshi.com/trade-api/v2"
MIN_GAP_S = float(os.environ.get("PILOT_KALSHI_GAP_S", "0.25"))   # polite pacing: <= 4 requests/s from this process


def _load_key(pem):
    if not pem:
        return None
    from cryptography.hazmat.primitives import serialization
    pem = pem.replace("\\n", "\n").strip() + "\n"
    return serialization.load_pem_private_key(pem.encode(), password=None)


def num(obj, field):
    """Numeric field that may come back as `field`, `field_fp` or `field_dollars`."""
    for k in (field, field + "_fp", field + "_dollars"):
        v = obj.get(k)
        if v not in (None, ""):
            return float(v)
    return 0.0


class Kalshi:
    def __init__(self, base=None, key_id=None, pem=None, session=None):
        self.base = (base or os.environ.get("KALSHI_API_BASE") or DEFAULT_BASE).rstrip("/")
        self.prefix = urlparse(self.base).path
        self.key_id = key_id if key_id is not None else os.environ.get("KALSHI_PILOT_KEY_ID")
        self._key = _load_key(pem if pem is not None else os.environ.get("KALSHI_PILOT_PRIVATE_KEY"))
        self.session = session or requests.Session()
        self._last = 0.0

    @property
    def authed(self):
        return bool(self.key_id and self._key)

    def _headers(self, method, path):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ed25519, padding
        ts = str(int(time.time() * 1000))
        msg = (ts + method + self.prefix + path).encode()
        if isinstance(self._key, ed25519.Ed25519PrivateKey):
            sig = self._key.sign(msg)
        else:
            sig = self._key.sign(msg, padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
                                 hashes.SHA256())
        return {"KALSHI-ACCESS-KEY": self.key_id, "KALSHI-ACCESS-TIMESTAMP": ts,
                "KALSHI-ACCESS-SIGNATURE": base64.b64encode(sig).decode()}

    def req(self, method, path, params=None, body=None, auth=False):
        if auth and not self.authed:
            raise RuntimeError("authenticated call without pilot credentials")
        for attempt in range(7):
            wait = self._last + MIN_GAP_S - time.time()
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            headers = {"Content-Type": "application/json"}
            if self.authed:
                headers.update(self._headers(method, path))
            try:
                r = self.session.request(method, self.base + path, params=params, json=body, headers=headers, timeout=20)
            except (requests.ConnectionError, requests.Timeout):
                if attempt == 6:
                    raise
                time.sleep(min(30, 0.5 * 2 ** attempt))
                continue
            if r.status_code == 429 or r.status_code >= 500:
                if attempt == 6:
                    break
                time.sleep(min(30, float(r.headers.get("Retry-After") or 0) or 0.5 * 2 ** attempt))
                continue
            break
        r.raise_for_status()
        return r.json() if r.content else {}

    # ---- public market data ----
    def markets(self, series=None, event=None, status="open"):
        out, cursor = [], None
        for _ in range(20):
            p = {"limit": 1000}
            if status:
                p["status"] = status
            if series:
                p["series_ticker"] = series
            if event:
                p["event_ticker"] = event
            if cursor:
                p["cursor"] = cursor
            d = self.req("GET", "/markets", params=p)
            out.extend(d.get("markets") or [])
            cursor = d.get("cursor")
            if not cursor:
                break
        return out

    def market(self, ticker):
        return self.req("GET", f"/markets/{ticker}").get("market") or {}

    def orderbook(self, ticker, depth=10):
        d = self.req("GET", f"/markets/{ticker}/orderbook", params={"depth": depth})
        return d.get("orderbook_fp") or d.get("orderbook") or {}

    def candles(self, series, ticker, start_ts, end_ts, period=60):
        d = self.req("GET", f"/series/{series}/markets/{ticker}/candlesticks",
                     params={"start_ts": int(start_ts), "end_ts": int(end_ts), "period_interval": int(period)})
        return d.get("candlesticks") or []

    def trades(self, ticker, min_ts, max_pages=5):
        out, cursor = [], None
        for _ in range(max_pages):
            p = {"ticker": ticker, "min_ts": int(min_ts), "limit": 1000}
            if cursor:
                p["cursor"] = cursor
            d = self.req("GET", "/markets/trades", params=p)
            out.extend(d.get("trades") or [])
            cursor = d.get("cursor")
            if not cursor:
                break
        return out

    # ---- portfolio (authenticated) ----
    def shard_balances(self):
        r = self.req("GET", "/portfolio/balance", auth=True)
        out = {int(b["exchange_index"]): float(b["balance"]) for b in r.get("balance_breakdown") or []}
        return out or {0: int(r.get("balance", 0)) / 100}

    def resting_orders(self):
        out, cursor = [], None
        for _ in range(20):
            p = {"status": "resting", "limit": 1000}
            if cursor:
                p["cursor"] = cursor
            d = self.req("GET", "/portfolio/orders", params=p, auth=True)
            out.extend(d.get("orders") or [])
            cursor = d.get("cursor")
            if not cursor:
                break
        return out

    def orders_for(self, ticker, min_ts):
        """Our account's orders on one market created since min_ts (any status): finds an order whose create call
        errored after Kalshi accepted it, by its client_order_id."""
        d = self.req("GET", "/portfolio/orders", params={"ticker": ticker, "min_ts": int(min_ts), "limit": 1000}, auth=True)
        return d.get("orders") or []

    def order(self, order_id):
        return self.req("GET", f"/portfolio/orders/{order_id}", auth=True).get("order") or {}

    def fills(self, min_ts, max_pages=20):
        out, cursor = [], None
        for _ in range(max_pages):
            p = {"min_ts": int(min_ts), "limit": 1000}
            if cursor:
                p["cursor"] = cursor
            d = self.req("GET", "/portfolio/fills", params=p, auth=True)
            out.extend(d.get("fills") or [])
            cursor = d.get("cursor")
            if not cursor:
                break
        return out

    def positions(self):
        out, cursor = [], None
        for _ in range(20):
            p = {"limit": 1000}
            if cursor:
                p["cursor"] = cursor
            d = self.req("GET", "/portfolio/positions", params=p, auth=True)
            out.extend(d.get("market_positions") or [])
            cursor = d.get("cursor")
            if not cursor:
                break
        return out

    # ---- writes: only called by core.Trader ----
    def create_order(self, ticker, book_side, count, yes_price, coid, post_only, tif, expiration_ts=None, reduce_only=False):
        body = {"ticker": ticker, "client_order_id": coid, "side": book_side,
                "count": str(int(count)) if float(count).is_integer() else f"{count:.2f}",
                "price": f"{yes_price:.4f}", "time_in_force": tif, "self_trade_prevention_type": "taker_at_cross"}
        if post_only:
            body["post_only"] = True
        if reduce_only:
            body["reduce_only"] = True
        if expiration_ts:
            body["expiration_time"] = int(expiration_ts)
        return self.req("POST", "/portfolio/events/orders", body=body, auth=True)

    def cancel(self, order_id, ticker):
        try:
            return self.req("DELETE", f"/portfolio/events/orders/{order_id}", params={"market_ticker": ticker}, auth=True)
        except requests.HTTPError as e:
            if getattr(e.response, "status_code", None) == 404:
                return {"status": "gone"}
            raise


def new_coid(prefix):
    return prefix + uuid.uuid4().hex[:24]


def top(book):
    """(best YES bid, best YES ask) in dollars from a V2 orderbook; None for an empty side."""
    def lv(side):
        raw = book.get(side + "_dollars")
        if raw is not None:
            return [(float(p), float(q)) for p, q in raw if float(q) > 0]
        raw = book.get(side)
        return [(int(p) / 100, float(q)) for p, q in (raw or []) if float(q) > 0]
    yb, nb = lv("yes"), lv("no")
    ybid = max(p for p, _ in yb) if yb else None
    nbid = max(p for p, _ in nb) if nb else None
    return ybid, (round(1 - nbid, 4) if nbid is not None else None)
