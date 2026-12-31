"""H146 live pilot: deep resting bids that catch dumps on long-dated BTC/ETH contracts (approved 2026-12-23).

Universe: open markets in the series below (prospective_spec.md's list) on the allowed exchange shards (ALLOWED_SHARDS,
pilot.yml: shards 0 and 2 since 2026-12-30), >= 3 days to close, two-sided book with spread <= 30c,
>= 3 valid hourly mids in the last 6 h. Fair = median of the as-of hourly mids (spread <= 30c) at the 6 whole hours in
(H - 6 h, H]. Post-only YES bid at fair - 25c and NO bid at (1 - fair) - 25c (cents, rounded down), only when >= 10c;
DVOL lognormal / barrier veto (skip a side when the model's fair < bid + 5c; no veto when the model cannot run).
Re-quote every whole hour at the hour's fresh fair (prospective_spec.md): a resting bid is kept, with its queue place,
only when the new price and size are identical; otherwise it is cancelled and replaced. Pulled inside 3 days.
At most one entry fill per market per 24 h, one open position per event (once a market of an event holds a position,
no bids stay or go up anywhere in the event until it is closed; bids on several markets of an event are allowed). Exit: post-only sell at
max(fair_now - 5c, entry + 3c), sold at the bid after 24 h. Size 1 (0.5 when price > 60c). Cap $5 at risk.
Kill: realized <= -$2.50, one event < -$1.50, mean realized < -5c/ct after 15 fills, or < 30% of strict
print-throughs at our price filled us (evaluated from PT_MIN events on). Duration: 3 weeks or 40 fills.

Approved deviations from prospective_spec.md (the pilot proposal Ian approved on 2026-12-23, "H146: your proposed pilot,
at most $5 at risk", says otherwise; see pilot/README.md):
- size: "1 contract per fill, or fractional (0.5) when the price is > 60c" (pilot_proposal.md, Size); the spec scores 1.
- DVOL veto: "The DVOL lognormal (terminal) and driftless barrier (touch) models ... serve only as a veto ... skip a bid
  when the model puts the side's fair below the bid price + 5c" (pilot_proposal.md, Rule); the spec has no veto.
- $5 cap: "Max $5 at risk across all open bids and positions" (pilot_proposal.md, Size); the spec has no cap and defines
  no priority among bids, so the runner keeps longest-dated first, then cheaper (CAP_ORDER).
- quote at H: the live book (/markets) at H + 1 min, where the spec uses the recorded L2 book (candle fallback). Each
  quote row also logs the hour-H candle mid (candle_mid_h) and the fair it would give (fair_candle) to measure the gap.
"""
import datetime as dt
import math
import os
import re
import statistics

from core import CAP, ET, iso, now_ts, parse_ts, taker_fee
from kx import num
from spot import YEAR, p_above, p_touch

P = "h146"
SERIES = ["KXBTCMAXY", "KXBTCMINY", "KXETHMAXY", "KXETHMINY", "KXBTCMAXMON", "KXBTCMINMON", "KXETHMAXMON",
          "KXETHMINMON", "KXBTCY", "KXETHY", "KXBTCPRICE", "KXBTCMAX100", "KXBTCMAX150", "KXBTCMAXW"]
TERMINAL = {"KXBTCY", "KXETHY"}
# Exchange shards H146 may trade (collateral is per shard: an unfunded shard rejects orders, and free cash is checked
# per shard before every live order). Code default shard 0; pilot.yml sets PILOT_H146_SHARDS=0,2 since 2026-12-30,
# when the shard-0 universe emptied (every eligible market of the spec's series was on shard 2). A dry run has no
# collateral, so the shard does not change the rule.
ALLOWED_SHARDS = frozenset(int(x) for x in os.environ.get("PILOT_H146_SHARDS", "0").split(",") if x.strip())
SHARDS = ALLOWED_SHARDS                      # old name
MIN_DAYS, MAX_SPREAD, OFFSET, MIN_PRICE, VETO = 3.0, 0.30, 0.25, 0.10, 0.05
EXIT_DISC, EXIT_MIN, EXIT_AFTER_S = 0.05, 0.03, 86400
KILL_LOSS, KILL_EVENT, KILL_MEAN, KILL_MEAN_AFTER, PT_RATE, PT_MIN = -2.50, -1.50, -0.05, 15, 0.30, 5
MAX_FILLS, MAX_DAYS = 40, 21
EXIT_POLL_S = 300
MON = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"


# ---------------- pure helpers (unit-tested)
def candle_ba(c):
    g = lambda d: (d or {}).get("close_dollars", (d or {}).get("close"))  # noqa: E731
    f = lambda x: None if x in (None, "") else float(x)  # noqa: E731
    yb, ya = f(g(c.get("yes_bid"))), f(g(c.get("yes_ask")))
    if yb is not None and yb > 1.5:          # integer cents
        yb /= 100
    if ya is not None and ya > 1.5:
        ya /= 100
    return yb, ya


def valid_mid(yb, ya):
    if yb is None or ya is None:
        return None
    if 0 < yb < ya < 1 and ya - yb <= MAX_SPREAD + 1e-9:
        return (yb + ya) / 2
    return None


def asof_mids(candles, hours):
    """As-of mid at each hour: the last candle closing at or before it (forward-filled <= 7 days), valid or None."""
    cs = sorted(candles, key=lambda c: c.get("end_period_ts", 0))
    out = []
    for h in hours:
        best = None
        for c in cs:
            if c.get("end_period_ts", 0) <= h:
                best = c
            else:
                break
        if best is None or h - best["end_period_ts"] > 7 * 86400:
            out.append(None)
        else:
            out.append(valid_mid(*candle_ba(best)))
    return out


def fair_from(mids):
    v = [m for m in mids if m is not None]
    return statistics.median(v) if len(v) >= 3 else None


def bid_prices(fair):
    """(YES bid, NO bid) in dollars, rounded down to the cent; None when < 10c."""
    y = math.floor((fair - OFFSET) * 100 + 1e-9) / 100
    n = math.floor((1 - fair - OFFSET) * 100 + 1e-9) / 100
    return (y if y >= MIN_PRICE - 1e-9 else None), (n if n >= MIN_PRICE - 1e-9 else None)


HALF_SIZE_ABOVE = 0.60       # pilot_proposal.md: "1 contract per fill, or fractional (0.5) when the price is > 60c"
CAP_ORDER = "longest-dated first, then cheaper"   # the spec defines no priority (it has no cap); see README


def size_for(price):
    """Pilot proposal size (approved deviation from the spec's 1 contract): 1, or 0.5 when the price is > 60c."""
    return 0.5 if price > HALF_SIZE_ABOVE + 1e-9 else 1.0


def cap_key(c):
    """Order in which candidates are kept under the $5 cap: longest-dated first (14+ d earned most), then cheaper."""
    return (-c["days"], c["price"])


def exit_price(side_fair, entry):
    return min(0.99, math.ceil(max(side_fair - EXIT_DISC, entry + EXIT_MIN) * 100 - 1e-9) / 100)


def deadline(rules, close_ts):
    """Barrier deadline from rules_primary (last date in the text, time after it, default 11:59 PM ET); H124 common."""
    txt = (rules or "").replace("\n", " ")
    ds = list(re.finditer(rf"({MON})[a-z]*\.? (\d{{1,2}}), (\d{{4}})|(\d{{1,2}})/(\d{{1,2}})/(\d{{4}})", txt))
    if not ds:
        return close_ts
    d = ds[-1]
    if d.group(1):
        day = dt.datetime.strptime(f"{d.group(1)} {d.group(2)} {d.group(3)}", "%b %d %Y")
    else:
        day = dt.datetime(int(d.group(6)), int(d.group(4)), int(d.group(5)))
    tm = re.match(r"[^.;]{0,20}?(\d{1,2}):(\d{2}) ?([AP]M)", txt[d.end():])
    h, mi = ((int(tm.group(1)) % 12 + (12 if tm.group(3) == "PM" else 0)), int(tm.group(2))) if tm else (23, 59)
    return day.replace(hour=h, minute=mi, tzinfo=ET).timestamp() + (59 if (h, mi) == (23, 59) else 0)


def model_yes(m, S, sigma, now):
    """Model P(YES) for a market, or None when the structure is unknown."""
    st, fl, cp = m.get("strike_type"), m.get("floor_strike"), m.get("cap_strike")
    series = m.get("_series") or m["event_ticker"].split("-")[0]
    T = deadline(m.get("rules_primary"), parse_ts(m["close_time"]))
    tau = (T - now) / YEAR
    if tau <= 0 or not S or not sigma:
        return None
    if series in TERMINAL:
        if st == "greater" and fl is not None:
            return p_above(S, float(fl), sigma, tau)
        if st == "less" and cp is not None:
            return 1 - p_above(S, float(cp), sigma, tau)
        if st == "between" and fl is not None and cp is not None:
            return max(0.0, p_above(S, float(fl), sigma, tau) - p_above(S, float(cp), sigma, tau))
        return None
    if st in ("greater", "greater_or_equal") and fl is not None:
        return p_touch(S, float(fl), sigma, tau, True)
    if st in ("less", "less_or_equal") and cp is not None:
        return p_touch(S, float(cp), sigma, tau, False)
    return None


class H146:
    def __init__(self, k, spot, ledger, trader, store, live_reads):
        self.k, self.spot, self.ledger, self.tr, self.store = k, spot, ledger, trader, store
        self.live_reads = live_reads
        self.candles = {}          # ticker -> list
        self.fairs = {}            # ticker -> (fair, hour)
        self.markets = {}          # ticker -> market
        self.last_hour = None
        self.last_exit = 0
        self.kill_reason = None
        self.pt = {}               # order_id -> {"through_ts": ts or None, "checked": ts}

    def restore(self, evs):
        for e in evs:
            if e.get("pilot") != P:
                continue
            if e["kind"] == "kill":
                self.kill_reason = e.get("reason")
            elif e["kind"] == "h146_quote" and e.get("hour"):
                # hand-over: the previous run already quoted this hour; quote each hour once (next at H + 1 h + 1 min)
                h = parse_ts(e["hour"])
                if h is not None and (self.last_hour is None or h > self.last_hour):
                    self.last_hour = h
            elif e["kind"] == "h146_printthrough":
                self.pt[e["order_id"]] = {"through_ts": e.get("through_ts"), "checked": e["t"]}
        if self.kill_reason:
            self.tr.killed.add(P)

    # ---------------- duration
    def live_start(self):
        ts = [o["placed_ts"] for o in self.ledger.orders.values() if o["pilot"] == P and o.get("mode") == "live"]
        return min(ts) if ts else None

    def duration_over(self, now):
        b = self.ledger.book(P)
        if b["filled_orders"] >= MAX_FILLS:
            return f"{b['filled_orders']} fills >= {MAX_FILLS}"
        st = self.live_start()
        if st and now >= st + MAX_DAYS * 86400:
            return f"{MAX_DAYS} days since the first live order ({iso(st)})"
        return None

    # ---------------- tick
    def tick(self, now):
        hour = int(now // 3600) * 3600
        # whole hour + 1 min (the hour's candle has closed); each hour is quoted once, also across runs (restore())
        if (self.last_hour is None or hour > self.last_hour) and now - hour >= 60:
            self.last_hour = hour
            try:
                self.requote(now, hour)
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="h146 requote", pilot=P, error=repr(e)[:500])
            try:
                self.printthrough(now)
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="h146 printthrough", pilot=P, error=repr(e)[:500])
        if now - self.last_exit >= EXIT_POLL_S:
            self.last_exit = now
            self.manage_exits(now)
        self.check_kill()

    # ---------------- requote
    def universe(self):
        ms = []
        for s in SERIES:
            for m in self.k.markets(series=s):
                m["_series"] = s
                ms.append(m)
        return ms

    def fair(self, m, hour):
        tk, s = m["ticker"], m["_series"]
        have = self.candles.get(tk, [])
        start = (max(c["end_period_ts"] for c in have) - 3600) if have else hour - 7 * 86400 - 6 * 3600
        new = self.k.candles(s, tk, start, hour, period=60)
        merged = {c["end_period_ts"]: c for c in have + new if c.get("end_period_ts")}
        cs = [merged[t] for t in sorted(merged) if t >= hour - 8 * 86400]
        self.candles[tk] = cs
        hours = [hour - 3600 * i for i in range(5, 0, -1)]
        mids = asof_mids(cs, hours)
        yb, ya = (float(m.get("yes_bid_dollars") or 0) or None), (float(m.get("yes_ask_dollars") or 0) or None)
        mids.append(valid_mid(yb, ya))            # hour H: the book standing now (its candle may not be out yet)
        # logged only (accepted deviation, live book vs the spec's recorded book): the hour-H candle's mid when that
        # candle is already out, and the fair it would give in place of the live book
        ch = next((c for c in cs if c.get("end_period_ts") == hour), None)
        cmid = valid_mid(*candle_ba(ch)) if ch else None
        fair_c = fair_from(mids[:-1] + [cmid]) if ch else None
        return fair_from(mids), mids, cmid, fair_c

    def conflicts(self):
        """Markets where the account holds a non-pilot position or non-pilot resting order: never traded."""
        if not self.live_reads:
            return set(), {}
        own = {t: p["q"] for t, p in self.ledger.book(P)["open"].items()}
        out = set()
        for p in self.k.positions():
            tk = p.get("ticker") or p.get("market_ticker")
            if abs(num(p, "position") - own.get(tk, 0.0)) > 1e-6:
                out.add(tk)
        resting = self.k.resting_orders()
        for o in resting:
            if not (o.get("client_order_id") or "").startswith("h146-"):
                out.add(o.get("ticker"))
        return out, resting

    def requote(self, now, hour):
        ms = self.universe()
        conflict, resting = self.conflicts()
        free = None                       # shard -> free cash (cash minus all resting buys on it), live reads only
        if self.live_reads:
            bal = self.k.shard_balances()
            free = {s: bal.get(s, 0.0) for s in ALLOWED_SHARDS}
            for o in resting:
                s = o.get("exchange_index") or 0
                if s in free:
                    free[s] -= num(o, "remaining_count") * float(o.get("yes_price_dollars" if o.get("book_side") == "bid"
                                                                     else "no_price_dollars") or 0)
        coin_in = {}
        try:
            coin_in = {c: (self.spot.last_close(c + "USDT"), self.spot.dvol(c)) for c in ("BTC", "ETH")}
        except Exception as e:  # noqa: BLE001
            self.store.log("h146_veto_unavailable", pilot=P, error=repr(e)[:300])
        book = self.ledger.book(P)
        open_events = {self.ledger.meta.get(t, {}).get("event") or t.rsplit("-", 1)[0] for t in book["open"]}
        recent_fill = {f["ticker"] for f in book["entry_fills"].values() if f["ts"] and now - f["ts"] < 86400}
        stop_new = self.kill_reason or (self.tr.stopped and "global STOP") or self.duration_over(now)
        rows, cands, eligible, note_rows = [], [], {}, {}
        skipped = {"shard": 0, "days": 0, "book": 0, "mids": 0, "conflict": 0}
        by_shard = {}                     # eligible markets per exchange shard (str key, JSON-safe)
        for m in ms:
            tk = m["ticker"]
            self.markets[tk] = m
            self.ledger.meta.setdefault(tk, {})["event"] = m["event_ticker"]
            days = (parse_ts(m["close_time"]) - now) / 86400
            if m.get("exchange_index") not in ALLOWED_SHARDS:
                skipped["shard"] += 1; continue
            if days < MIN_DAYS:
                skipped["days"] += 1; continue
            yb, ya = (float(m.get("yes_bid_dollars") or 0) or None), (float(m.get("yes_ask_dollars") or 0) or None)
            if valid_mid(yb, ya) is None:
                skipped["book"] += 1; continue
            if tk in conflict:
                skipped["conflict"] += 1; continue
            try:
                f, mids, cmid, fair_c = self.fair(m, hour)
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="h146 candles", pilot=P, ticker=tk, error=repr(e)[:200])
                continue
            if f is None:
                skipped["mids"] += 1; continue
            self.fairs[tk] = (f, hour)
            eligible[tk] = f
            by_shard[str(m.get("exchange_index"))] = by_shard.get(str(m.get("exchange_index")), 0) + 1
            coin = "ETH" if "ETH" in m["_series"] else "BTC"
            S, sig = coin_in.get(coin, (None, None))
            try:
                pm = model_yes(m, S, sig, now)
            except Exception:  # noqa: BLE001
                pm = None
            yb_p, nb_p = bid_prices(f)
            row = dict(ticker=tk, event=m["event_ticker"], shard=m.get("exchange_index"), days=round(days, 2), yes_bid=yb, yes_ask=ya,
                       mids=[None if x is None else round(x, 4) for x in mids], fair=round(f, 4),
                       model_yes=None if pm is None else round(pm, 4), bids={},
                       candle_mid_h=None if cmid is None else round(cmid, 4),
                       fair_candle=None if fair_c is None else round(fair_c, 4))
            for side, price in (("yes", yb_p), ("no", nb_p)):
                if price is None:
                    row["bids"][side] = "below 10c"; continue
                if (side == "yes" and ya is not None and price >= ya - 1e-9) or (side == "no" and yb is not None and price >= 1 - yb - 1e-9):
                    row["bids"][side] = f"{price:.2f} would cross (post-only)"; continue
                if pm is None:
                    veto_note = "model unavailable: no veto"
                else:
                    ms_ = pm if side == "yes" else 1 - pm
                    if ms_ < price + VETO - 1e-9:
                        row["bids"][side] = f"{price:.2f} vetoed (model {ms_:.3f} < bid + 5c)"; continue
                    veto_note = f"model {ms_:.3f}"
                if tk in recent_fill:
                    row["bids"][side] = f"{price:.2f} blocked: fill in last 24 h"; continue
                if m["event_ticker"] in open_events:
                    row["bids"][side] = f"{price:.2f} blocked: open position in event"; continue
                row["bids"][side] = f"{price:.2f} ({veto_note})"
                note_rows[tk] = row
                cands.append(dict(ticker=tk, event=m["event_ticker"], side=side, price=price, fair=f, days=days,
                                  shard=m.get("exchange_index"), size=size_for(price)))
            rows.append(row)
        # existing entry bids, every hour: keep (queue place) only when this hour's spec price and size are identical
        kept = self.reconcile(cands, eligible, stop_new)
        placed = []
        if not stop_new:
            cands.sort(key=cap_key)
            for c in cands:
                if (c["ticker"], c["side"]) in kept:
                    continue
                cost = c["price"] * c["size"]
                if free is not None and cost > free.get(c["shard"], 0.0) + 1e-9:
                    self.store.log("refused", pilot=P, ticker=c["ticker"], side=c["side"], price=c["price"],
                                   reason=f"shard {c['shard']} free cash {free.get(c['shard'], 0.0):.2f} < {cost:.2f}")
                    continue
                if self.ledger.at_risk(P) + cost > CAP[P] + 1e-9:
                    note_rows[c["ticker"]]["bids"][c["side"]] += f" not placed: ${CAP[P]:.2f} cap"
                    continue                                       # cap reached: counted once below
                o = self.tr.place(P, "entry", c["ticker"], c["event"], c["side"], "buy", c["price"], c["size"],
                                  post_only=True, shard=c["shard"], meta=dict(fair=c["fair"], hour=hour))
                if o:
                    placed.append(o["order_id"])
                    if free is not None:
                        free[c["shard"]] -= cost
        n_cap = sum(1 for c in cands if (c["ticker"], c["side"]) not in kept and
                    not any(self.ledger.orders[x]["ticker"] == c["ticker"] and self.ledger.orders[x]["side"] == c["side"] for x in placed))
        self.store.log("h146_quote", pilot=P, hour=iso(hour), n_universe=len(ms), skipped=skipped, n_eligible=len(eligible),
                       eligible_by_shard=by_shard, shards=sorted(ALLOWED_SHARDS), n_candidates=len(cands), kept=len(kept), placed=len(placed), not_placed_cap=n_cap if not stop_new else 0,
                       at_risk=round(self.ledger.at_risk(P), 4), cap=CAP[P], cap_order=CAP_ORDER, stop_new=stop_new, spot_dvol=coin_in,
                       run_id=os.environ.get("GITHUB_RUN_ID"), markets=rows)

    def reconcile(self, cands, eligible, stop_new):
        """Hourly re-quote of the resting entry bids (prospective_spec.md: "cancelled and replaced at the new price, or
        kept with their queue place if the price is unchanged"). A bid is kept only when this hour's candidate for its
        (ticker, side) has the identical price and size, and at most one bid per (ticker, side) is kept; every other
        resting entry bid is cancelled. Returns the kept (ticker, side) keys."""
        want = {(c["ticker"], c["side"]): c for c in cands}
        kept = set()
        for o in sorted(self.ledger.open_orders(P, "entry"), key=lambda o: o.get("placed_ts") or 0):
            key = (o["ticker"], o["side"])
            c = want.get(key)
            reason = None
            if stop_new:
                reason = f"no new entries: {stop_new}"
            elif o["ticker"] not in eligible:
                reason = "market no longer eligible (inside 3 days / book / mids / conflict)"
            elif c is None:
                reason = "side no longer quotable (veto / < 10c / cross / blocked)"
            elif key in kept:
                reason = "duplicate bid on the same market side"
            elif abs(o["price"] - c["price"]) > 1e-9 or abs(o.get("remaining", o["count"]) - c["size"]) > 1e-9:
                reason = (f"hourly re-quote: {o['price']:.2f} x {o.get('remaining', o['count']):g} -> "
                          f"{c['price']:.2f} x {c['size']:g} (fair {c['fair']:.4f})")
            if reason:
                self.tr.cancel(o["order_id"], reason)
            else:
                kept.add(key)
        return kept

    # ---------------- fills and exits
    def on_fill(self, f):
        self.store.log("fill", pilot=P, order_id=f["order_id"], order_kind=f.get("kind"), ticker=f["ticker"],
                       side=f["side"], price=f["price"], count=f["count"], fee=f["fee"],
                       fill_ts=iso(f["ts"]) if f["ts"] else None, is_taker=f.get("is_taker"))
        if f.get("kind") == "entry":
            ev = f.get("event") or self.ledger.meta.get(f["ticker"], {}).get("event")
            for o in self.ledger.open_orders(P, "entry"):
                if o["order_id"] != f["order_id"] and (o["ticker"] == f["ticker"] or o.get("event") == ev):
                    self.tr.cancel(o["order_id"], "entry fill: one fill per market per 24 h / one position per event")
            self.manage_exits(now_ts(), only=f["ticker"])
        self.check_kill()

    def _side_bid(self, tk):
        from kx import top
        yb, ya = top(self.k.orderbook(tk))
        return yb, ya

    def manage_exits(self, now, only=None):
        book = self.ledger.book(P)
        for tk, p in book["open"].items():
            if only and tk != only:
                continue
            side, n = p["side"], round(p["n"], 2)
            entry = p["avg"] if side == "yes" else 1 - p["avg"]
            exits = [o for o in self.ledger.open_orders(P, "exit") if o["ticker"] == tk]
            if n < 0.01:
                continue
            try:
                yb, ya = self._side_bid(tk)
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="h146 exit book", pilot=P, ticker=tk, error=repr(e)[:200]); continue
            bid = yb if side == "yes" else (None if ya is None else round(1 - ya, 2))
            if p["since"] and now - p["since"] >= EXIT_AFTER_S:
                for o in exits:
                    self.tr.cancel(o["order_id"], "24 h exit at the bid")
                if bid and bid >= 0.01:
                    self.tr.place(P, "exit", tk, None, side, "sell", bid, n, post_only=False, tif="immediate_or_cancel",
                                  meta=dict(reason="24 h: sell at the bid", entry=entry, taker_fee_est=taker_fee(bid, n)))
                else:
                    self.store.log("h146_exit_nobid", pilot=P, ticker=tk, side=side, n=n)
                continue
            fv = self.fairs.get(tk, (None,))[0]
            side_fair = None if fv is None else (fv if side == "yes" else 1 - fv)
            target = exit_price(side_fair if side_fair is not None else 0.0, entry)
            ok = [o for o in exits if abs(o["price"] - target) < 1e-9 and abs(o["remaining"] - n) < 0.011]
            if ok:
                continue
            for o in exits:
                self.tr.cancel(o["order_id"], f"re-price exit to {target:.2f}")
            if bid is not None and bid >= target - 1e-9:
                self.tr.place(P, "exit", tk, None, side, "sell", target, n, post_only=False, tif="immediate_or_cancel",
                              meta=dict(reason="bid already >= exit target", entry=entry, fair=side_fair))
            else:
                self.tr.place(P, "exit", tk, None, side, "sell", target, n, post_only=True,
                              meta=dict(reason="exit max(fair-5c, entry+3c)", entry=entry, fair=side_fair))

    # ---------------- print-through reality check (kill rule 4)
    def printthrough(self, now):
        orders = [o for o in self.ledger.orders.values() if o["pilot"] == P and o.get("kind") == "entry"
                  and o.get("mode") == "live" and self.pt.get(o["order_id"], {}).get("through_ts") is None
                  and (o["status"] == "resting" or now - (o.get("cancel_ts") or now) < 7200)]
        by_tk = {}
        for o in orders:
            by_tk.setdefault(o["ticker"], []).append(o)
        for tk, os_ in by_tk.items():
            since = min(self.pt.get(o["order_id"], {}).get("checked") or o["placed_ts"] for o in os_)
            trs = self.k.trades(tk, since)
            for o in os_:
                end = o.get("cancel_ts") or now
                for t in trs:
                    ts, yp = parse_ts(t.get("created_time")), float(t.get("yes_price_dollars") or 0) or num(t, "yes_price") / 100
                    if not (o["placed_ts"] < ts <= end):
                        continue
                    through = yp < o["price"] - 1e-9 if o["side"] == "yes" else yp > 1 - o["price"] + 1e-9
                    if through:
                        self.pt[o["order_id"]] = {"through_ts": ts, "checked": now}
                        filled = any(f["order_id"] == o["order_id"] for f in self.ledger.fills.values())
                        self.store.log("h146_printthrough", pilot=P, order_id=o["order_id"], ticker=tk, side=o["side"],
                                       price=o["price"], through_ts=ts, print_yes_price=yp, filled=filled)
                        break
                else:
                    self.pt.setdefault(o["order_id"], {"through_ts": None})["checked"] = now

    def pt_stats(self):
        ev = [oid for oid, v in self.pt.items() if v.get("through_ts")]
        filled = sum(1 for oid in ev if any(f["order_id"] == oid for f in self.ledger.fills.values()))
        return len(ev), filled

    # ---------------- kill
    def check_kill(self):
        if self.kill_reason:
            return
        b = self.ledger.book(P)
        n_pt, n_pt_f = self.pt_stats()
        worst = min(b["by_event"].items(), key=lambda kv: kv[1], default=(None, 0.0))
        if b["realized"] <= KILL_LOSS + 1e-9:
            self.kill(f"cumulative realized {b['realized']:.2f} <= {KILL_LOSS:.2f}")
        elif worst[1] < KILL_EVENT - 1e-9:
            self.kill(f"event {worst[0]} realized {worst[1]:.2f} < {KILL_EVENT:.2f}")
        elif b["filled_orders"] >= KILL_MEAN_AFTER and b["closed"] > 0 and b["realized"] / b["closed"] < KILL_MEAN - 1e-9:
            self.kill(f"mean realized {100 * b['realized'] / b['closed']:.2f}c/ct < -5c after {b['filled_orders']} fills")
        elif n_pt >= PT_MIN and n_pt_f / n_pt < PT_RATE - 1e-9:
            self.kill(f"only {n_pt_f}/{n_pt} strict print-throughs at our price filled us (< 30%)")

    def kill(self, reason):
        if self.kill_reason:
            return
        self.kill_reason = reason
        self.tr.killed.add(P)
        self.store.log("kill", pilot=P, reason=reason)
        self.tr.cancel_all(P, kind="entry", reason="kill: " + reason)     # exits keep running to unwind positions

    def status(self, now):
        b = self.ledger.book(P)
        n_pt, n_pt_f = self.pt_stats()
        worst = min(b["by_event"].items(), key=lambda kv: kv[1], default=(None, 0.0))
        mean = b["realized"] / b["closed"] if b["closed"] else None
        return {"kill": self.kill_reason, "realized": round(b["realized"], 4), "worst_event": worst,
                "fills": b["filled_orders"], "closed_contracts": b["closed"], "mean_realized_per_ct": mean,
                "printthroughs": n_pt, "printthroughs_filled": n_pt_f, "at_risk": self.ledger.at_risk(P), "cap": CAP[P],
                "open_positions": b["open"], "duration_over": self.duration_over(now),
                "live_start": iso(self.live_start()) if self.live_start() else None,
                "rules": {"realized<=-2.50": b["realized"] <= KILL_LOSS, "event<-1.50": worst[1] < KILL_EVENT,
                          "mean<-5c_after_15": bool(b["filled_orders"] >= KILL_MEAN_AFTER and mean is not None and mean < KILL_MEAN),
                          "printthrough_fill_rate<30%": bool(n_pt >= PT_MIN and n_pt_f / n_pt < PT_RATE)}}
