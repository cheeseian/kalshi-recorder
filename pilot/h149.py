"""H149 live pilot: far-OTM maker NO on the KXBTCD / KXETHD 17:00 ET ladders (approved by the owner 2026-12-23).

At 13:00 ET: S0 = Binance last 1m close, sd = sqrt(mean r^2 of the last 1,440 1m log returns) x sqrt(240),
K = lowest listed strike >= S0 exp(1.5 sd). Post-only NO bid at q = 1 - yes_ask (+1c if spread >= 2c), only when
0.50 <= q <= 0.99, 2 contracts (fractional if shard cash is short), never re-priced, one order per coin per day.
Cancel as soon as the spot 1m high reaches S0 + 0.5 (K - S0) (checked every SPOT_POLL_S <= 30 s), else rest to the
close. Fills held to settlement. Kill: realized <= -$3, 3 losing fills, or any fill after the cancel level was reached.
Duration: 3 weeks or 40 filled orders. Cap: $3.96 at risk.
"""
import math
import os

from core import CAP, et_at, et_date, iso, now_ts, parse_ts
from kx import num, top
from spot import far_strike, h149_inputs, no_bid_price

P = "h149"
SERIES = {"KXBTCD": "BTCUSDT", "KXETHD": "ETHUSDT"}
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
K_SD, HORIZON_MIN = 1.5, 240
SIZE = 2.0
GRACE_S = 300                 # decide within 5 min of 13:00 ET, else the day is skipped (the rule is "at 13:00")
SPOT_POLL_S = float(os.environ.get("PILOT_H149_POLL_S", "10"))
SETTLE_POLL_S = 300
KILL_LOSS, KILL_LOSERS, MAX_FILLED, MAX_DAYS = -3.00, 3, 40, 21


def event_ticker(series, d):
    return f"{series}-{d:%y}{MON[d.month - 1]}{d:%d}17"


class H149:
    def __init__(self, k, spot, ledger, trader, store, live_reads):
        self.k, self.spot, self.ledger, self.tr, self.store = k, spot, ledger, trader, store
        self.live_reads = live_reads          # authenticated reads allowed (credentials present)
        self.dec = {}                         # event -> decision dict
        self.missed = set()
        self.last_spot, self.last_settle = {}, {}
        self.kill_reason = None

    # ---------------- restart
    def restore(self, evs):
        for e in evs:
            if e.get("pilot") != P:
                continue
            if e["kind"] == "h149_decision" and not e.get("replay"):
                self.dec[e["event"]] = dict(e)
            elif e["kind"] == "h149_order" and e["event"] in self.dec:
                self.dec[e["event"]]["order_id"] = e.get("order_id")
            elif e["kind"] == "h149_level_hit" and e["event"] in self.dec:
                self.dec[e["event"]]["level_hit_ts"] = e["t"]
            elif e["kind"] == "h149_missed":
                self.missed.add(e["event"])
            elif e["kind"] == "kill":
                self.kill_reason = e.get("reason")
        if self.kill_reason:
            self.tr.killed.add(P)
        for d in self.dec.values():               # spot highs since t are re-read on the first poll
            d.setdefault("max_high", None)

    # ---------------- duration
    def live_start(self):
        ts = [o["placed_ts"] for o in self.ledger.orders.values() if o["pilot"] == P and o.get("mode") == "live"]
        return min(ts) if ts else None

    def duration_over(self, now):
        st = self.live_start()
        b = self.ledger.book(P)
        if b["filled_orders"] >= MAX_FILLED:
            return f"{b['filled_orders']} filled orders >= {MAX_FILLED}"
        if st and now >= st + MAX_DAYS * 86400:
            return f"{MAX_DAYS} days since the first live order ({iso(st)})"
        return None

    # ---------------- main tick
    def tick(self, now):
        d = et_date(now)
        t, close = et_at(d, 13), et_at(d, 17)
        for series in SERIES:
            ev = event_ticker(series, d)
            if ev in self.dec or ev in self.missed:
                continue
            if t <= now < t + GRACE_S:
                self.decide(series, d, t, close)
            elif t + GRACE_S <= now < close:
                self.missed.add(ev)
                self.store.log("h149_missed", pilot=P, event=ev, reason="runner not up within 5 min of 13:00 ET")
                if os.environ.get("PILOT_H149_REPLAY") == "1":
                    self.decide(series, d, t, close, replay=True)
        self.monitor(now)
        self.settle(now)

    # ---------------- decision
    def decide(self, series, d, t, close, replay=False):
        sym, ev = SERIES[series], event_ticker(series, d)
        row = dict(pilot=P, event=ev, series=series, symbol=sym, t_decision=iso(t), close=iso(close), replay=replay)
        try:
            ms = [m for m in self.k.markets(event=ev, status=None) if m.get("strike_type") == "greater"
                  and m.get("floor_strike") is not None and m.get("status") in ("active", "open", None, "initialized")]
            if replay:
                ms = ms or [m for m in self.k.markets(event=ev, status=None) if m.get("strike_type") == "greater"]
            bars = self.spot.klines(sym, (t - 1445 * 60) * 1000, (t - 60) * 1000)
        except Exception as e:  # noqa: BLE001
            self.store.log("h149_decision", action="none", reason=f"data error {e!r}"[:300], **row)
            if not replay:
                self.dec[ev] = dict(row, action="none")
            return
        inp = h149_inputs(bars, t)
        if not ms or inp is None:
            row.update(action="none", reason="no ladder" if not ms else "spot gap / too few bars", n_markets=len(ms),
                       n_bars=len(bars))
            self.store.log("h149_decision", **row)
            if not replay:
                self.dec[ev] = row
            return
        S0, sd, bar_end = inp
        strikes = {float(m["floor_strike"]): m for m in ms}
        K = far_strike(strikes, S0, sd, K_SD)
        row.update(S0=S0, sd=round(sd, 6), K_target=round(S0 * math.exp(K_SD * sd), 2), last_bar_end=iso(bar_end),
                   n_strikes=len(strikes))
        if K is None:
            row.update(action="none", reason="no strike >= target")
            self.store.log("h149_decision", **row)
            if not replay:
                self.dec[ev] = row
            return
        m = strikes[K]
        level = S0 + 0.5 * (K - S0)
        row.update(K=K, ticker=m["ticker"], cancel_level=round(level, 2), shard=m.get("exchange_index"))
        if replay:
            yb, ya = self._candle_quote(series, m["ticker"], t)
            row["quote_source"] = "1m candle ending at or before 13:00 ET (replay)"
        else:
            yb, ya = top(self.k.orderbook(m["ticker"]))
            row["quote_source"] = "live orderbook"
        q = no_bid_price(yb, ya)
        row.update(yes_bid=yb, yes_ask=ya, q=q)
        if q is None:
            row.update(action="none", reason="q outside [0.50, 0.99] or no YES ask")
            self.store.log("h149_decision", **row)
            if not replay:
                self.dec[ev] = row
            return
        if replay:
            row.update(action="replay_only", size=SIZE)
            self.store.log("h149_decision", **row)
            return
        why = self.kill_reason or (self.tr.stopped and "global STOP") or self.duration_over(now_ts())
        if why:
            row.update(action="none", reason=f"no new orders: {why}")
            self.store.log("h149_decision", **row)
            self.dec[ev] = row
            return
        size, cash_note = self._size(q, m.get("exchange_index"))
        row.update(size=size, cash=cash_note)
        if size < 0.01:
            row.update(action="none", reason="no shard cash")
            self.store.log("h149_decision", **row)
            self.dec[ev] = row
            return
        row["action"] = "place"
        self.store.log("h149_decision", **row)
        self.dec[ev] = dict(row, max_high=None)
        o = self.tr.place(P, "entry", m["ticker"], ev, "no", "buy", q, size, post_only=True, expiration_ts=int(close),
                          shard=m.get("exchange_index"), meta=dict(S0=S0, K=K, cancel_level=level, expires_ts=close))
        self.dec[ev]["order_id"] = o and o["order_id"]
        self.store.log("h149_order", pilot=P, event=ev, order_id=o and o["order_id"], placed=bool(o))

    def _candle_quote(self, series, ticker, t):
        try:
            cs = self.k.candles(series, ticker, t - 1800, t, period=1)
        except Exception:  # noqa: BLE001
            return None, None
        best = None
        for c in cs:
            e = c.get("end_period_ts", 0)
            if t - 1800 <= e <= t and (best is None or e > best["end_period_ts"]):
                best = c
        if not best:
            return None, None
        g = lambda d: (d or {}).get("close_dollars", (d or {}).get("close"))  # noqa: E731
        f = lambda x: None if x in (None, "") else float(x)  # noqa: E731
        return f(g(best.get("yes_bid"))), f(g(best.get("yes_ask")))

    def _size(self, q, shard):
        """2 contracts, or fewer (0.01 lots) when the market's shard has less free cash; never more than the cap."""
        n = SIZE
        room = CAP[P] - self.ledger.at_risk(P)
        n = min(n, math.floor(room / q * 100 + 1e-9) / 100)
        if not self.live_reads:
            return max(0.0, n), "unknown (no credentials: dry run)"
        try:
            cash = self.k.shard_balances().get(int(shard if shard is not None else 2), 0.0)
            reserved = sum(num(o, "remaining_count") * float(o.get("yes_price_dollars" if o.get("book_side") == "bid"
                                                                     else "no_price_dollars") or 0)
                           for o in self.k.resting_orders() if o.get("exchange_index") == shard)
        except Exception as e:  # noqa: BLE001
            return 0.0, f"balance error {e!r}"[:200]
        free = cash - reserved
        n = min(n, math.floor(max(0.0, free) / (q * 1.001) * 100) / 100)
        return max(0.0, n), f"shard {shard} cash {cash:.2f}, reserved {reserved:.2f}"

    # ---------------- cancel monitor
    def monitor(self, now):
        for ev, d in self.dec.items():
            if d.get("action") != "place" or d.get("level_hit_ts"):
                continue
            close = parse_ts(d["close"])
            if now > close + 60:
                continue
            oid = d.get("order_id")
            o = self.ledger.orders.get(oid) if oid else None
            if now - self.last_spot.get(ev, 0) < SPOT_POLL_S:
                continue
            self.last_spot[ev] = now
            t = parse_ts(d["t_decision"])
            try:
                start = d.get("_last_bar") or t
                bars = self.spot.klines(d["symbol"], int(start * 1000), int(now * 1000))
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="h149 spot poll", pilot=P, event=ev, error=repr(e)[:300])
                continue
            bars = [b for b in bars if b["t"] >= t - 1e-9]
            if bars:
                hi = max(b["h"] for b in bars)
                d["max_high"] = hi if d.get("max_high") is None else max(d["max_high"], hi)
                d["_last_bar"] = bars[-1]["t"]
            if d.get("max_high") is not None and d["max_high"] >= d["cancel_level"]:
                d["level_hit_ts"] = now
                self.store.log("h149_level_hit", pilot=P, event=ev, ticker=d.get("ticker"), high=d["max_high"],
                               cancel_level=d["cancel_level"], S0=d["S0"], K=d["K"])
                if o and o.get("status") == "resting":
                    self.tr.cancel(oid, f"spot high {d['max_high']} >= cancel level {d['cancel_level']}")

    # ---------------- fills / settlement / kill
    def on_fill(self, f):
        d = next((x for x in self.dec.values() if x.get("order_id") == f["order_id"]), None)
        hit = d and d.get("level_hit_ts")
        self.store.log("fill", pilot=P, order_id=f["order_id"], ticker=f["ticker"], side=f["side"], price=f["price"],
                       count=f["count"], fee=f["fee"], fill_ts=iso(f["ts"]) if f["ts"] else None,
                       after_cancel_level=bool(hit and f["ts"] and f["ts"] > hit))
        if hit and f["ts"] and f["ts"] > hit:
            self.kill(f"fill {f['fill_id']} at {iso(f['ts'])} after the cancel level was reached at {iso(hit)}")

    def settle(self, now):
        for ev, d in self.dec.items():
            tk = d.get("ticker")
            if d.get("action") != "place" or not tk or tk in self.ledger.settled:
                continue
            if now < parse_ts(d["close"]) + 120 or now - self.last_settle.get(tk, 0) < SETTLE_POLL_S:
                continue
            self.last_settle[tk] = now
            try:
                m = self.k.market(tk)
            except Exception:  # noqa: BLE001
                continue
            if m.get("result") in ("yes", "no"):
                v = 1.0 if m["result"] == "yes" else 0.0
                self.ledger.settled[tk] = v
                b = self.ledger.book(P)
                self.store.log("settle", pilot=P, ticker=tk, event=ev, result=m["result"], value=v,
                               pnl_ticker=round(b["by_ticker"].get(tk, 0.0), 4), realized_total=round(b["realized"], 4))
        self.check_kill()

    def check_kill(self):
        if self.kill_reason:
            return
        b = self.ledger.book(P)
        if b["realized"] <= KILL_LOSS + 1e-9:
            self.kill(f"realized P&L {b['realized']:.2f} <= {KILL_LOSS:.2f}")
        elif len(self.ledger.losing_orders(P)) >= KILL_LOSERS:
            self.kill(f"{len(self.ledger.losing_orders(P))} losing fills >= {KILL_LOSERS}")

    def kill(self, reason):
        if self.kill_reason:
            return
        self.kill_reason = reason
        self.tr.killed.add(P)
        self.store.log("kill", pilot=P, reason=reason)
        self.tr.cancel_all(P, reason="kill: " + reason)

    def status(self, now):
        b = self.ledger.book(P)
        return {"kill": self.kill_reason, "realized": round(b["realized"], 4), "losing_fills": len(self.ledger.losing_orders(P)),
                "filled_orders": b["filled_orders"], "at_risk": self.ledger.at_risk(P), "cap": CAP[P],
                "duration_over": self.duration_over(now), "live_start": iso(self.live_start()) if self.live_start() else None,
                "rules": {"realized<=-3.00": b["realized"] <= KILL_LOSS, "losing_fills>=3": len(self.ledger.losing_orders(P)) >= KILL_LOSERS,
                          "fill_after_cancel_level": bool(self.kill_reason and "after the cancel level" in self.kill_reason)}}
