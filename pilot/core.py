"""Shared pilot machinery: JSONL store, ledger (orders / fills / P&L per pilot, rebuilt from Kalshi + the log), the
guarded Trader (dry-run, prefixes, hard caps, kill switch), fees and time helpers."""
import datetime as dt
import glob
import json
import math
import os
import time
import uuid
from zoneinfo import ZoneInfo

from kx import num, new_coid

ET = ZoneInfo("America/New_York")
PREFIX = {"h149": "h149-", "h146": "h146-"}
EXIT_PREFIX = {"h146": "h146-x-"}
CAP = {"h149": 3.96, "h146": 5.00}           # hard caps on $ at risk (open bids + cost of open positions)
PILOT_START = "2026-12-23T00:00:00Z"         # owner approval date; fills before it are never pilot fills
DUST = 1e-6


def now_ts():
    return time.time()


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def et_date(ts):
    return dt.datetime.fromtimestamp(ts, ET).date()


def et_at(date, hh, mm=0):
    return dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=ET).timestamp()


def maker_fee(p, n):
    return math.ceil(0.0175 * p * (1 - p) * n * 10000 - 1e-9) / 10000


def taker_fee(p, n):
    return math.ceil(0.07 * p * (1 - p) * n * 100 - 1e-9) / 100


def pilot_of(coid):
    for p, pre in PREFIX.items():
        if (coid or "").startswith(pre):
            return p
    return None


# ---------------------------------------------------------------- store
class Store:
    """Append-only JSONL event log (one file per UTC day) in the pilot-data checkout, plus summaries."""

    def __init__(self, root, mode="dry"):
        self.root = root
        self.mode = mode
        os.makedirs(os.path.join(root, "events"), exist_ok=True)
        self.dirty = False

    def log(self, kind, **kw):
        ts = kw.pop("ts", None) or now_ts()
        row = {"ts": iso(ts), "t": round(ts, 3), "kind": kind, "mode": kw.pop("mode", self.mode)}
        row.update(kw)
        fn = os.path.join(self.root, "events", dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d") + ".jsonl")
        with open(fn, "a") as f:
            f.write(json.dumps(row, default=str, separators=(",", ":")) + "\n")
        self.dirty = True
        return row

    def events(self):
        out = []
        for fn in sorted(glob.glob(os.path.join(self.root, "events", "*.jsonl"))):
            with open(fn) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            out.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
        return out

    def write(self, rel, text):
        fn = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        with open(fn, "w") as f:
            f.write(text)
        self.dirty = True


# ---------------------------------------------------------------- ledger
def yes_units(side, action, n, price):
    """A fill in YES units: (delta, yes price). Buying NO at p = selling YES at 1 - p."""
    if side == "yes":
        return (n if action == "buy" else -n), price
    return (-n if action == "buy" else n), round(1 - price, 4)


class Ledger:
    """Orders and fills of both pilots. Positions and realized P&L use average-cost accounting in YES units, from the
    pilot's OWN fills only (a market the live trader also holds never mixes into pilot P&L)."""

    def __init__(self):
        self.orders = {}     # order_id -> dict
        self.fills = {}      # fill_id -> dict
        self.settled = {}    # ticker -> YES settlement value
        self.meta = {}       # ticker -> {event, close_ts}

    # ----- orders
    def add_order(self, o):
        cur = self.orders.get(o["order_id"], {})
        cur.update({k: v for k, v in o.items() if v is not None})
        self.orders[o["order_id"]] = cur
        if cur.get("ticker") and cur.get("event"):
            self.meta.setdefault(cur["ticker"], {})["event"] = cur["event"]
        return cur

    def open_orders(self, pilot=None, kind=None):
        return [o for o in self.orders.values() if o.get("status") == "resting" and o.get("remaining", 0) > DUST
                and (pilot is None or o["pilot"] == pilot) and (kind is None or o.get("kind") == kind)]

    def apply_kalshi_order(self, k):
        """Update a known order from a Kalshi order object."""
        oid = k.get("order_id")
        o = self.orders.get(oid)
        if o is None:
            return None
        st = k.get("status")
        o["status"] = {"executed": "filled", "canceled": "canceled", "cancelled": "canceled"}.get(st, st or o.get("status"))
        has = lambda f: any(k.get(x) not in (None, "") for x in (f, f + "_fp"))  # noqa: E731
        if has("remaining_count"):          # the create response may omit fields: never zero a field that is absent
            o["remaining"] = num(k, "remaining_count")
        if has("fill_count"):
            o["filled"] = num(k, "fill_count")
        if not st and has("remaining_count") and o["remaining"] <= DUST:
            o["status"] = "filled" if o.get("filled", 0) > DUST else "canceled"
        if k.get("exchange_index") is not None:
            o["shard"] = k.get("exchange_index")
        return o

    # ----- fills
    def add_fill(self, f):
        if f["fill_id"] in self.fills:
            return False
        self.fills[f["fill_id"]] = f
        return True

    def kalshi_fill(self, k):
        """Normalize a Kalshi /portfolio/fills row for one of our orders (None if not ours)."""
        o = self.orders.get(k.get("order_id"))
        if o is None:
            return None
        n = num(k, "count")
        yp = float(k.get("yes_price_dollars") or 0) or (num(k, "yes_price") / 100 if k.get("yes_price") else 0)
        bs = k.get("book_side")
        d = n if bs == "bid" else -n if bs == "ask" else yes_units(o["side"], o["action"], n, o["price"])[0]
        price = yp if o["side"] == "yes" else round(1 - yp, 4)
        return {"fill_id": k.get("fill_id") or k.get("trade_id") or f"{k.get('order_id')}:{k.get('created_time')}:{n}",
                "order_id": o["order_id"], "pilot": o["pilot"], "kind": o.get("kind"), "ticker": o["ticker"],
                "event": o.get("event"), "side": o["side"], "action": o["action"], "price": price, "count": n,
                "yes_delta": d, "yes_price": yp, "fee": float(k.get("fee_cost") or 0), "ts": parse_ts(k.get("created_time")),
                "is_taker": bool(k.get("is_taker"))}

    def pilot_fills(self, pilot):
        return sorted((f for f in self.fills.values() if f["pilot"] == pilot), key=lambda f: f["ts"] or 0)

    # ----- P&L
    def book(self, pilot):
        """Positions, realized P&L (total / per event / per ticker), closed contracts and entry stats for one pilot."""
        pos, avg, real, closed, first = {}, {}, {}, {}, {}
        for f in self.pilot_fills(pilot):
            t, d, p = f["ticker"], f["yes_delta"], f["yes_price"]
            q, a = pos.get(t, 0.0), avg.get(t, 0.0)
            real[t] = real.get(t, 0.0) - f["fee"]
            if q * d < 0:
                c = min(abs(d), abs(q))
                real[t] += c * (p - a) * (1 if q > 0 else -1)
                closed[t] = closed.get(t, 0.0) + c
                q += c * (1 if d > 0 else -1)
                d -= c * (1 if d > 0 else -1)
            if abs(d) > DUST:
                a = (a * abs(q) + p * abs(d)) / (abs(q) + abs(d)) if q * d > 0 else p
                if abs(q) <= DUST:
                    first[t] = f["ts"]
                q += d
            pos[t], avg[t] = q, a
        for t, v in self.settled.items():
            q = pos.get(t, 0.0)
            if abs(q) > DUST:
                real[t] = real.get(t, 0.0) + q * (v - avg.get(t, 0.0))
                closed[t] = closed.get(t, 0.0) + abs(q)
                pos[t] = 0.0
        ev = {}
        for t, r in real.items():
            e = self.meta.get(t, {}).get("event") or t.rsplit("-", 1)[0]
            ev[e] = ev.get(e, 0.0) + r
        open_pos = {t: {"q": q, "avg": avg[t], "side": "yes" if q > 0 else "no", "n": abs(q),
                        "cost": abs(q) * (avg[t] if q > 0 else 1 - avg[t]), "since": first.get(t)}
                    for t, q in pos.items() if abs(q) > DUST}
        entries = {}
        for f in self.pilot_fills(pilot):
            if f.get("kind") == "entry":
                entries.setdefault(f["order_id"], f)
        return {"realized": sum(real.values()), "by_ticker": real, "by_event": ev, "closed": sum(closed.values()),
                "open": open_pos, "filled_orders": len(entries), "entry_fills": entries}

    def losing_orders(self, pilot):
        """Entry orders held to settlement that lost (H149: a NO filled and the market settled YES)."""
        out = []
        for o in self.orders.values():
            if o["pilot"] != pilot or o.get("kind") != "entry":
                continue
            fs = [f for f in self.fills.values() if f["order_id"] == o["order_id"]]
            v = self.settled.get(o["ticker"])
            if not fs or v is None:
                continue
            win = v if o["side"] == "yes" else 1 - v
            pnl = sum(f["count"] * (win - f["price"]) - f["fee"] for f in fs)
            if pnl < 0:
                out.append((o["order_id"], pnl))
        return out

    def at_risk(self, pilot):
        bids = sum(o["remaining"] * o["price"] for o in self.open_orders(pilot) if o["action"] == "buy")
        pos = sum(p["cost"] for p in self.book(pilot)["open"].values())
        return round(bids + pos, 6)


# ---------------------------------------------------------------- trader
class Trader:
    """The only path to Kalshi writes. Dry-run: logs the intended order with a fake id, never calls Kalshi. Enforces
    the per-pilot client_order_id prefix, the hard $ caps on every buy, the global STOP and the per-pilot kill."""

    def __init__(self, k, ledger, store, live=False):
        self.k, self.ledger, self.store, self.live = k, ledger, store, live
        self.stopped = False
        self.killed = set()

    def place(self, pilot, kind, ticker, event, side, action, price, count, post_only=True, tif="good_till_canceled",
              expiration_ts=None, shard=None, meta=None):
        price = round(float(price), 2)
        count = math.floor(float(count) * 100 + 1e-9) / 100
        base = dict(pilot=pilot, order_kind=kind, ticker=ticker, event=event, side=side, action=action, price=price,
                    count=count, post_only=post_only, tif=tif, shard=shard, meta=meta or {})
        if self.stopped:
            self.store.log("refused", reason="global STOP", **base); return None
        if count <= 0 or not (0.01 <= price <= 0.99):
            self.store.log("refused", reason="bad price/count", **base); return None
        if action == "buy":
            if pilot in self.killed:
                self.store.log("refused", reason="pilot killed", **base); return None
            risk = self.ledger.at_risk(pilot)
            if risk + price * count > CAP[pilot] + 1e-9:
                self.store.log("refused", reason=f"cap: at risk {risk:.4f} + {price * count:.4f} > {CAP[pilot]:.2f}", **base)
                return None
        prefix = EXIT_PREFIX[pilot] if kind == "exit" else PREFIX[pilot]
        coid = new_coid(prefix)
        assert coid.startswith(PREFIX[pilot])
        book_side = ("bid" if side == "yes" else "ask") if action == "buy" else ("ask" if side == "yes" else "bid")
        yes_price = price if side == "yes" else round(1 - price, 2)
        o = dict(pilot=pilot, kind=kind, ticker=ticker, event=event, side=side, action=action, price=price, count=count,
                 remaining=count, filled=0.0, coid=coid, placed_ts=now_ts(), status="resting", shard=shard, meta=meta or {})
        if not self.live:
            o.update(order_id="dry-" + uuid.uuid4().hex[:16], mode="dry")
            self.ledger.add_order(o)
            self.store.log("place", order_id=o["order_id"], coid=coid, book_side=book_side, yes_price=yes_price,
                           at_risk_before=self.ledger.at_risk(pilot) - (price * count if action == "buy" else 0), **base)
            return o
        self.store.log("intent", coid=coid, **base)
        try:
            r = self.k.create_order(ticker, book_side, count, yes_price, coid, post_only, tif, expiration_ts,
                                    reduce_only=(action == "sell" and tif == "immediate_or_cancel"))
        except Exception as e:  # noqa: BLE001 - logged, never retried blindly (a timeout may still have placed it)
            self.store.log("error", where="place", error=repr(e)[:500], coid=coid, **base)
            return self.recover(coid, base, now_ts() - 120)
        ko = r.get("order") or r
        o.update(order_id=ko.get("order_id"), mode="live", shard=ko.get("exchange_index", shard))
        self.ledger.add_order(o)
        self.ledger.apply_kalshi_order(ko)
        self.store.log("place", order_id=o["order_id"], coid=coid, book_side=book_side, yes_price=yes_price,
                       kalshi_status=ko.get("status"), kalshi_shard=ko.get("exchange_index"), **base)
        return o

    def recover(self, coid, base, since):
        """Find an order whose create call failed on our side but may have reached Kalshi (match by client_order_id)."""
        try:
            hits = [ko for ko in self.k.orders_for(base["ticker"], since) if ko.get("client_order_id") == coid]
        except Exception as e:  # noqa: BLE001
            self.store.log("error", where="recover", error=repr(e)[:300], coid=coid)
            return None
        if not hits:
            self.store.log("recover", coid=coid, found=False, ticker=base["ticker"], pilot=base["pilot"])
            return None
        ko = hits[0]
        o = dict(pilot=base["pilot"], kind=base["order_kind"], ticker=base["ticker"], event=base["event"], side=base["side"],
                 action=base["action"], price=base["price"], count=base["count"], remaining=base["count"], filled=0.0,
                 coid=coid, placed_ts=parse_ts(ko.get("created_time")) or now_ts(), status="resting",
                 shard=ko.get("exchange_index"), meta=base.get("meta") or {}, order_id=ko["order_id"], mode="live")
        self.ledger.add_order(o)
        self.ledger.apply_kalshi_order(ko)
        bs = ("bid" if o["side"] == "yes" else "ask") if o["action"] == "buy" else ("ask" if o["side"] == "yes" else "bid")
        self.store.log("place", order_id=o["order_id"], coid=coid, recovered=True, book_side=bs,
                       **{k: v for k, v in base.items()})
        return o

    def cancel(self, order_id, reason):
        o = self.ledger.orders.get(order_id)
        if o is None or not (o.get("coid") or "").startswith(PREFIX[o["pilot"]]):
            self.store.log("refused", reason="cancel of an order without a pilot prefix", order_id=order_id)
            return False
        if o.get("status") != "resting":
            return True
        if self.live and not str(order_id).startswith("dry-"):
            try:
                r = self.k.cancel(order_id, o["ticker"])
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="cancel", error=repr(e)[:500], order_id=order_id, pilot=o["pilot"],
                               ticker=o["ticker"], reason=reason)
                return False
            ko = r.get("order") or {}
            if ko:
                self.ledger.apply_kalshi_order(ko)
        o["status"] = "canceled"
        o["cancel_ts"] = now_ts()
        self.store.log("cancel", order_id=order_id, pilot=o["pilot"], ticker=o["ticker"], side=o["side"],
                       action=o["action"], price=o["price"], remaining=o.get("remaining"), order_kind=o.get("kind"),
                       reason=reason)
        return True

    def cancel_all(self, pilot=None, kind=None, reason=""):
        for o in list(self.ledger.open_orders(pilot, kind)):
            self.cancel(o["order_id"], reason)


# ---------------------------------------------------------------- rebuild
def rebuild(store, ledger, k, live_creds):
    """Restart safety: orders from the pilot-data log (place / cancel events), refreshed from Kalshi when we have
    credentials; Kalshi resting orders with a pilot prefix that the log does not know are returned as orphans (the
    caller cancels them); fills of our orders since PILOT_START; settlement values from the log."""
    evs = store.events()
    for e in evs:
        if e["kind"] == "place" and e.get("order_id"):
            ledger.add_order(dict(order_id=e["order_id"], pilot=e["pilot"], kind=e.get("order_kind"), ticker=e["ticker"],
                                  event=e.get("event"), side=e["side"], action=e["action"], price=e["price"],
                                  count=e["count"], remaining=e["count"], filled=0.0, coid=e.get("coid"),
                                  placed_ts=e["t"], status="resting", shard=e.get("shard"), mode=e.get("mode"),
                                  meta=e.get("meta") or {}))
        elif e["kind"] == "cancel" and e.get("order_id") in ledger.orders:
            ledger.orders[e["order_id"]].update(status="canceled", cancel_ts=e["t"])
        elif e["kind"] == "order_done" and e.get("order_id") in ledger.orders:
            ledger.orders[e["order_id"]].update(status=e.get("status"), remaining=e.get("remaining", 0))
        elif e["kind"] == "settle":
            ledger.settled[e["ticker"]] = e["value"]
        elif e["kind"] == "fill" and e.get("mode") == "dry":
            pass
    # dry orders past their expiry (e.g. H149 at the close) are not resting any more
    for o in ledger.orders.values():
        exp = (o.get("meta") or {}).get("expires_ts")
        if o.get("mode") == "dry" and exp and now_ts() > exp and o["status"] == "resting":
            o["status"] = "expired"
    orphans = []
    placed = {e.get("coid") for e in evs if e["kind"] == "place"}
    intents = [e for e in evs if e["kind"] == "intent" and e.get("mode") == "live" and e.get("coid") not in placed]
    if live_creds:
        tr = Trader(k, ledger, store, live=True)
        for e in intents:
            base = {x: e.get(x) for x in ("pilot", "order_kind", "ticker", "event", "side", "action", "price", "count", "meta")}
            tr.recover(e["coid"], base, e["t"] - 120)
        for o in list(ledger.orders.values()):
            if o.get("mode") == "live" and o["status"] == "resting":
                try:
                    ledger.apply_kalshi_order(k.order(o["order_id"]))
                except Exception as ex:  # noqa: BLE001
                    store.log("error", where="rebuild order", order_id=o["order_id"], error=repr(ex)[:300])
        for ko in k.resting_orders():
            p = pilot_of(ko.get("client_order_id"))
            if p and ko.get("order_id") not in ledger.orders:
                orphans.append(ko)
        for kf in k.fills(parse_ts(PILOT_START)):
            f = ledger.kalshi_fill(kf)
            if f:
                ledger.add_fill(f)
    return evs, orphans
