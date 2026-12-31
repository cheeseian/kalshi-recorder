"""Unit tests for the live pilots against mocked Kalshi / Binance (no network). Run: python -m pytest -q pilot/tests"""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import core  # noqa: E402
import h146 as H6  # noqa: E402
import h149 as H9  # noqa: E402
import run as R  # noqa: E402
import spot as SP  # noqa: E402
from core import Ledger, Store, Trader, et_at  # noqa: E402

D = __import__("datetime").date(2026, 12, 23)
T13 = et_at(D, 13)
CLOCK = T13 + 180


@pytest.fixture(autouse=True)
def pinned_clock(monkeypatch):
    """Every test runs at a fixed wall clock near its fixed test dates (Dec 23 2026 13:03 ET). Code that reads now_ts()
    (order placed/cancel times, on_fill's exit check, dry-order expiry, duration rules) would otherwise compare the real
    clock against those dates and break once enough real time has passed (the 24 h exit rule did on Dec 24). A test
    that needs another time patches its module's now_ts itself."""
    for mod in (core, H6, H9, R):
        monkeypatch.setattr(mod, "now_ts", lambda: CLOCK)


# ------------------------------------------------------------------ fakes
class FakeKalshi:
    def __init__(self, authed=False):
        self._authed = authed
        self.created, self.cancelled = [], []
        self.ladders, self.books, self.candles_by, self.trades_by = {}, {}, {}, {}
        self.series_markets = {}
        self.kfills, self.korders, self.resting = [], {}, []
        self.cash = {0: 10.0, 2: 10.0}
        self.positions_ = []
        self.results = {}

    @property
    def authed(self):
        return self._authed

    def markets(self, series=None, event=None, status="open"):
        if event:
            return self.ladders.get(event, [])
        return self.series_markets.get(series, [])

    def market(self, t):
        return {"ticker": t, "result": self.results.get(t, "")}

    def orderbook(self, t, depth=10):
        return self.books.get(t, {})

    def candles(self, s, t, a, b, period=60):
        return [c for c in self.candles_by.get(t, []) if a <= c["end_period_ts"] <= b]

    def trades(self, t, min_ts, max_pages=5):
        return self.trades_by.get(t, [])

    def shard_balances(self):
        return dict(self.cash)

    def resting_orders(self):
        return list(self.resting)

    def orders_for(self, t, min_ts):
        return [o for o in self.korders.values() if o["ticker"] == t]

    def order(self, oid):
        return self.korders.get(oid, {"order_id": oid, "status": "canceled", "remaining_count": 0, "fill_count": 0})

    def fills(self, min_ts, max_pages=20):
        return list(self.kfills)

    def positions(self):
        return list(self.positions_)

    def create_order(self, ticker, book_side, count, yes_price, coid, post_only, tif, expiration_ts=None, reduce_only=False):
        oid = f"k{len(self.created) + 1}"
        o = {"order_id": oid, "client_order_id": coid, "ticker": ticker, "book_side": book_side, "status": "resting",
             "remaining_count": count, "fill_count": 0, "yes_price_dollars": f"{yes_price:.4f}", "exchange_index": 2}
        self.created.append(dict(o, post_only=post_only, tif=tif))
        self.korders[oid] = o
        return {"order": o}

    def cancel(self, oid, ticker):
        self.cancelled.append(oid)
        if oid in self.korders:
            self.korders[oid]["status"] = "canceled"
        return {"order": {"order_id": oid, "status": "canceled", "remaining_count": 0}}


class FakeSpot:
    def __init__(self, bars=None, last=None, dvol=None):
        self.bars = bars or {}
        self.last, self.dv = last or {}, dvol or {}

    def klines(self, sym, a_ms, b_ms):
        return [b for b in self.bars.get(sym, []) if a_ms / 1000 <= b["t"] <= b_ms / 1000]

    def last_close(self, sym):
        return self.last[sym]

    def dvol(self, coin):
        return self.dv.get(coin)


def flat_bars(t_end, S, n=1500, step=0.0005):
    """n 1m bars ending at t_end, alternating +/- step log returns around S (sd per minute = step)."""
    out, p = [], S
    for i in range(n):
        t = t_end - (n - i) * 60
        p = S * math.exp(step if i % 2 else 0)
        out.append({"t": t, "o": p, "h": p, "l": p, "c": p})
    return out


def env(tmp_path, live=False, authed=None):
    k = FakeKalshi(authed=live if authed is None else authed)
    st = Store(str(tmp_path), mode="live" if live else "dry")
    lg = Ledger()
    tr = Trader(k, lg, st, live=live)
    return k, st, lg, tr


# ------------------------------------------------------------------ H149 decision math
def test_h149_inputs_and_strike():
    bars = flat_bars(T13, 100000.0)
    S0, sd, end = SP.h149_inputs(bars, T13)
    r = [math.log(bars[i]["c"] / bars[i - 1]["c"]) for i in range(len(bars) - 1440, len(bars))]
    assert S0 == bars[-1]["c"] and end == T13
    assert sd == pytest.approx(math.sqrt(sum(x * x for x in r) / 1440) * math.sqrt(240))
    strikes = [100999.99 + 250 * i for i in range(40)]
    K = SP.far_strike(strikes, S0, sd, 1.5)
    assert K >= S0 * math.exp(1.5 * sd) and all(s < S0 * math.exp(1.5 * sd) for s in strikes if s < K)


def test_h149_inputs_gap_and_incomplete_bar():
    bars = flat_bars(T13, 100000.0)
    assert SP.h149_inputs(bars[:-300], T13) is None          # stale spot
    gap = bars[:600] + bars[700:]
    assert SP.h149_inputs(gap, T13) is None                   # missing bars inside the window
    inprog = bars + [{"t": T13, "o": 1, "h": 1, "l": 1, "c": 1}]
    assert SP.h149_inputs(inprog, T13)[0] == bars[-1]["c"]   # the bar still open at t is not used


@pytest.mark.parametrize("yb,ya,q", [(0.03, 0.05, 0.96), (0.04, 0.05, 0.95), (None, 0.04, 0.97), (0.0, 0.02, 0.99),
                                     (0.55, 0.60, None), (0.00, 0.01, 0.99), (0.01, None, None)])
def test_no_bid_price(yb, ya, q):
    assert SP.no_bid_price(yb, ya) == q


def ladder(S0=100000.0):
    return [{"ticker": f"KXBTCD-26DEC2317-T{100999.99 + 250 * i:.2f}", "floor_strike": 100999.99 + 250 * i,
             "strike_type": "greater", "status": "active", "exchange_index": 2, "event_ticker": "KXBTCD-26DEC2317"}
            for i in range(60)]


def h149_env(tmp_path, live=False):
    k, st, lg, tr = env(tmp_path, live=live)
    bars = flat_bars(T13, 100000.0, step=0.002)
    sp = FakeSpot({"BTCUSDT": bars, "ETHUSDT": []})
    k.ladders["KXBTCD-26DEC2317"] = ladder()
    S0, sd, _ = SP.h149_inputs(bars, T13)
    K = SP.far_strike([m["floor_strike"] for m in ladder()], S0, sd, 1.5)
    tk = f"KXBTCD-26DEC2317-T{K:.2f}"
    k.books[tk] = {"yes_dollars": [["0.0300", "100"]], "no_dollars": [["0.9500", "500"]]}   # yes ask 0.05
    h = H9.H149(k, sp, lg, tr, st, live_reads=live)
    return k, st, lg, tr, sp, h, tk, S0, K


def test_h149_decide_places_one_post_only_no_bid(tmp_path):
    k, st, lg, tr, sp, h, tk, S0, K = h149_env(tmp_path, live=True)
    h.tick(T13 + 5)
    h.tick(T13 + 6)                                           # never a second order the same day
    assert len(k.created) == 1
    o = k.created[0]
    assert o["ticker"] == tk and o["book_side"] == "ask" and o["post_only"] and o["client_order_id"].startswith("h149-")
    assert o["yes_price_dollars"] == "0.0400" and o["remaining_count"] == 2.0   # q = 0.96 (spread 2c -> +1c)
    d = h.dec["KXBTCD-26DEC2317"]
    assert d["q"] == 0.96 and d["cancel_level"] == pytest.approx(S0 + 0.5 * (K - S0), abs=0.01)
    assert "KXETHD-26DEC2317" in h.dec and h.dec["KXETHD-26DEC2317"]["action"] == "none"


def test_h149_dry_run_places_nothing(tmp_path):
    k, st, lg, tr, sp, h, tk, S0, K = h149_env(tmp_path, live=False)
    h.tick(T13 + 5)
    assert k.created == [] and any(e["kind"] == "place" and e["mode"] == "dry" for e in st.events())


def test_h149_missed_window(tmp_path):
    k, st, lg, tr, sp, h, tk, S0, K = h149_env(tmp_path, live=True)
    h.tick(T13 + 400)
    assert k.created == [] and "KXBTCD-26DEC2317" in h.missed


def test_h149_cancel_on_level_and_kill_on_late_fill(tmp_path):
    k, st, lg, tr, sp, h, tk, S0, K = h149_env(tmp_path, live=True)
    h.tick(T13 + 5)
    oid = h.dec["KXBTCD-26DEC2317"]["order_id"]
    lvl = h.dec["KXBTCD-26DEC2317"]["cancel_level"]
    sp.bars["BTCUSDT"].append({"t": T13 + 600, "o": S0, "h": lvl - 1, "l": S0, "c": S0})
    h.tick(T13 + 700)
    assert k.cancelled == []
    sp.bars["BTCUSDT"].append({"t": T13 + 660, "o": S0, "h": lvl + 1, "l": S0, "c": S0})
    h.tick(T13 + 730)
    assert k.cancelled == [oid] and lg.orders[oid]["status"] == "canceled"
    f = lg.kalshi_fill({"order_id": oid, "trade_id": "t1", "count_fp": "1", "yes_price_dollars": "0.04", "book_side": "ask",
                        "fee_cost": "0.0007", "created_time": core.iso(T13 + 760)})
    lg.add_fill(f)
    h.on_fill(f)
    assert h.kill_reason and "after the cancel level" in h.kill_reason and "h149" in tr.killed


def fill(lg, oid, ts, n, yes_price, book_side, fid):
    f = lg.kalshi_fill({"order_id": oid, "trade_id": fid, "count_fp": str(n), "yes_price_dollars": str(yes_price),
                        "book_side": book_side, "fee_cost": "0", "created_time": core.iso(ts)})
    lg.add_fill(f)
    return f


def add_order(lg, oid, pilot, ticker, side, price, count, kind="entry", event=None, status="resting", ts=T13):
    lg.add_order(dict(order_id=oid, pilot=pilot, kind=kind, ticker=ticker, event=event or ticker.rsplit("-", 1)[0], side=side,
                      action="buy" if kind == "entry" else "sell", price=price, count=count, remaining=count, filled=0.0,
                      coid=core.PREFIX[pilot] + oid, placed_ts=ts, status=status, mode="live", meta={}))


def test_h149_kill_rules_realized_and_losers(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    h = H9.H149(k, FakeSpot(), lg, tr, st, True)
    for i in range(2):
        add_order(lg, f"o{i}", "h149", f"KXBTCD-26DEC{20 + i}17-T1", "no", 0.95, 2, status="filled")
        fill(lg, f"o{i}", T13 + i, 2, 0.05, "ask", f"f{i}")
        lg.settled[f"KXBTCD-26DEC{20 + i}17-T1"] = 1.0       # YES: each NO loses 1.90
    h.check_kill()
    assert h.kill_reason and "realized" in h.kill_reason      # -3.80 <= -3.00
    k2, st2, lg2, tr2 = env(tmp_path / "b", live=True)
    h2 = H9.H149(k2, FakeSpot(), lg2, tr2, st2, True)
    for i in range(3):
        add_order(lg2, f"o{i}", "h149", f"KXETHD-26DEC{20 + i}17-T1", "no", 0.97, 0.3, status="filled")
        fill(lg2, f"o{i}", T13 + i, 0.3, 0.03, "ask", f"f{i}")
        lg2.settled[f"KXETHD-26DEC{20 + i}17-T1"] = 1.0      # 3 x -0.29 = -0.87: only the loser count trips
    h2.check_kill()
    assert h2.kill_reason and "losing fills" in h2.kill_reason


def test_cap_refuses(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    assert tr.place("h149", "entry", "A-1", "A", "no", "buy", 0.99, 2) is not None
    assert tr.place("h149", "entry", "B-1", "B", "no", "buy", 0.99, 2) is not None      # 3.96 exactly
    assert tr.place("h149", "entry", "C-1", "C", "no", "buy", 0.50, 0.01) is None      # would exceed
    assert len(k.created) == 2 and any(e["kind"] == "refused" and "cap" in e["reason"] for e in st.events())
    for i in range(12):
        tr.place("h146", "entry", f"M{i}-1", f"M{i}", "yes", "buy", 0.45, 1)
    assert sum(1 for c in k.created if c["client_order_id"].startswith("h146-")) == 11      # 11 x 0.45 = 4.95
    assert lg.at_risk("h146") == pytest.approx(4.95)


def test_position_counts_toward_cap(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    add_order(lg, "x", "h146", "KXBTCMAXY-26DEC31-1", "yes", 0.40, 1, status="filled")
    fill(lg, "x", T13, 1, 0.40, "bid", "fx")
    lg.orders["x"]["remaining"] = 0
    assert lg.at_risk("h146") == pytest.approx(0.40)
    for i in range(20):
        tr.place("h146", "entry", f"M{i}-1", f"M{i}", "no", "buy", 0.50, 1)
    assert lg.at_risk("h146") == pytest.approx(4.90)


def test_trader_never_cancels_foreign_orders(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    lg.add_order(dict(order_id="kb1", pilot="h146", ticker="X-1", side="yes", action="buy", price=0.3, count=1, remaining=1,
                      coid="kbot-abc", status="resting", placed_ts=T13))
    assert tr.cancel("kb1", "test") is False and k.cancelled == []


def test_stop_cancels_only_pilot_orders(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    tr.place("h149", "entry", "A-1", "A", "no", "buy", 0.95, 2)
    tr.place("h146", "entry", "B-1", "B", "yes", "buy", 0.30, 1)
    tr.stopped = True
    tr.cancel_all(reason="stop")
    assert sorted(k.cancelled) == ["k1", "k2"]
    assert tr.place("h146", "entry", "C-1", "C", "yes", "buy", 0.30, 1) is None


# ------------------------------------------------------------------ H146 math
def test_h146_fair_and_bids():
    H = 1_800_000_000 - 1_800_000_000 % 3600
    cs = [{"end_period_ts": H - 3600 * i, "yes_bid": {"close_dollars": b}, "yes_ask": {"close_dollars": a}}
          for i, (b, a) in zip(range(7, 0, -1), [("0.40", "0.50"), ("0.41", "0.47"), ("0.10", "0.60"), ("0.42", "0.46"),
                                                  ("0.43", "0.47"), ("0.44", "0.48"), ("0.40", "0.44")])]
    hours = [H - 3600 * i for i in range(5, 0, -1)]
    mids = H6.asof_mids(cs, hours)
    assert mids[0] is None                         # 0.10/0.60: spread 50c is not a valid mid
    assert mids[1:] == [pytest.approx(0.44), pytest.approx(0.45), pytest.approx(0.46), pytest.approx(0.42)]
    assert H6.fair_from(mids + [0.43]) == pytest.approx(0.44)
    assert H6.fair_from([None, None, 0.4, 0.5, None]) is None
    assert H6.bid_prices(0.44) == (0.19, 0.31)
    assert H6.bid_prices(0.30) == (None, 0.45)     # 0.05 < 10c
    assert H6.size_for(0.65) == 0.5 and H6.size_for(0.60) == 1.0
    assert H6.exit_price(0.50, 0.19) == 0.45 and H6.exit_price(0.20, 0.19) == 0.22


def test_asof_forward_fill_limit():
    H = 1_800_000_000 - 1_800_000_000 % 3600
    cs = [{"end_period_ts": H - 8 * 86400, "yes_bid": {"close": 40}, "yes_ask": {"close": 44}}]
    assert H6.asof_mids(cs, [H]) == [None]
    cs = [{"end_period_ts": H - 6 * 86400, "yes_bid": {"close": 40}, "yes_ask": {"close": 44}}]
    assert H6.asof_mids(cs, [H]) == [pytest.approx(0.42)]


def test_model_and_deadline():
    m = {"ticker": "KXBTCMAXY-26DEC31-109999.99", "event_ticker": "KXBTCMAXY-26DEC31", "strike_type": "greater",
         "floor_strike": 109999.99, "close_time": "2027-01-01T04:59:00Z", "_series": "KXBTCMAXY",
         "rules_primary": "If the Bitcoin spot price ... is above $109999.99 starting 01/02/2026 06:00 PM and before Dec 31, 2026 at 11:59 PM ET, then"}
    T = H6.deadline(m["rules_primary"], 0)
    assert core.iso(T) == "2027-01-01T04:59:59Z"
    p = H6.model_yes(m, 47000.0, 0.6, T13)
    assert 0 <= p < 0.001
    m2 = dict(m, strike_type="less", floor_strike=None, cap_strike=40000, ticker="KXBTCMINY-27JAN01-40000",
              event_ticker="KXBTCMINY-27JAN01", _series="KXBTCMINY")
    assert 0.05 < H6.model_yes(m2, 47000.0, 0.6, T13) < 0.6
    m3 = dict(m, _series="KXBTCY", strike_type="between", floor_strike=45000, cap_strike=50000, event_ticker="KXBTCY-27JAN0100")
    assert 0.2 < H6.model_yes(m3, 47000.0, 0.6, T13) < 0.8


def h146_market(tk, ev, yb, ya, days=30, shard=0, st="greater", fl=50000.0, series="KXBTCMAXMON"):
    return {"ticker": tk, "event_ticker": ev, "yes_bid_dollars": f"{yb:.4f}", "yes_ask_dollars": f"{ya:.4f}",
            "close_time": core.iso(T13 + days * 86400), "exchange_index": shard, "strike_type": st, "floor_strike": fl,
            "rules_primary": "", "_series": series}


def candles_const(H, b, a, n=10):
    return [{"end_period_ts": H - 3600 * i, "yes_bid": {"close_dollars": str(b)}, "yes_ask": {"close_dollars": str(a)}}
            for i in range(n, 0, -1)]


def h146_env(tmp_path, live=False, authed=None):
    k, st, lg, tr = env(tmp_path, live=live, authed=authed)
    sp = FakeSpot(last={"BTCUSDT": 47000.0, "ETHUSDT": 3000.0}, dvol={})      # no DVOL: veto skipped and logged
    h = H6.H146(k, sp, lg, tr, st, live_reads=live if authed is None else authed)
    return k, st, lg, tr, sp, h


def test_h146_requote_places_filters_and_keeps(tmp_path):
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    k.series_markets["KXBTCMAXMON"] = [
        h146_market("E1-A", "E1", 0.42, 0.46),
        h146_market("E1-B", "E1", 0.02, 0.05),                          # fair 3.5c: YES bid < 10c, NO bid 71c
        h146_market("E2-A", "E2", 0.40, 0.48, days=2),                  # inside 3 days
        h146_market("E3-A", "E3", 0.40, 0.48, shard=2),                 # wrong shard
        h146_market("E4-A", "E4", 0.10, 0.60),                          # spread 50c
    ]
    k.candles_by = {"E1-A": candles_const(H, 0.42, 0.46), "E1-B": candles_const(H, 0.02, 0.05)}
    h.requote(now, H)
    placed = {(c["ticker"], c["book_side"], c["yes_price_dollars"]) for c in k.created}
    assert ("E1-A", "bid", "0.1900") in placed and ("E1-A", "ask", "0.6900") in placed   # YES 19c, NO 31c (yes 0.69)
    assert ("E1-B", "ask", f"{1 - 0.71:.4f}") in placed and not any(c[0] == "E1-B" and c[1] == "bid" for c in placed)
    assert all(c["client_order_id"].startswith("h146-") and c["post_only"] for c in k.created)
    q = [e for e in st.events() if e["kind"] == "h146_quote"][-1]
    assert q["skipped"]["days"] == 1 and q["skipped"]["shard"] == 1 and q["skipped"]["book"] == 1
    n0 = len(k.created)
    h.requote(now + 3600, H + 3600)                                     # same fair: bids kept (queue priority)
    assert len(k.created) == n0 and k.cancelled == []
    k.series_markets["KXBTCMAXMON"][0] = h146_market("E1-A", "E1", 0.50, 0.54)
    k.candles_by["E1-A"] = candles_const(H + 7200, 0.50, 0.54)
    h.requote(now + 7200, H + 7200)                                     # fair moved 8c: cancel and re-quote
    assert len(k.cancelled) == 2 and len(k.created) == n0 + 2


def test_h146_cap_binds(tmp_path):
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    ms = [h146_market(f"E{i}-A", f"E{i}", 0.48, 0.52, days=10 + i) for i in range(20)]
    k.series_markets["KXBTCMAXMON"] = ms
    k.candles_by = {m["ticker"]: candles_const(H, 0.48, 0.52) for m in ms}
    h.requote(now, H)
    assert lg.at_risk("h146") <= 5.0 + 1e-9 and len(k.created) == 20    # 20 x 0.25 = 5.00
    assert [e for e in st.events() if e["kind"] == "h146_quote"][-1]["not_placed_cap"] == 20


def test_h146_conflict_with_trader_position(tmp_path):
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    k.series_markets["KXBTCMAXMON"] = [h146_market("E1-A", "E1", 0.42, 0.46)]
    k.candles_by = {"E1-A": candles_const(H, 0.42, 0.46)}
    k.positions_ = [{"ticker": "E1-A", "position_fp": "3"}]              # the live trader holds it
    h.requote(now, H)
    assert k.created == []


def test_h146_fill_cancels_event_and_rests_exit(tmp_path, monkeypatch):
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    monkeypatch.setattr(H6, "now_ts", lambda: now + 60)   # on_fill reads the clock; pin it so the 24 h exit rule can't fire
    H = int(now // 3600) * 3600
    k.series_markets["KXBTCMAXMON"] = [h146_market("E1-A", "E1", 0.42, 0.46), h146_market("E1-B", "E1", 0.62, 0.66)]
    k.candles_by = {"E1-A": candles_const(H, 0.42, 0.46), "E1-B": candles_const(H, 0.62, 0.66)}
    h.requote(now, H)
    yes_a = next(o for o in lg.orders.values() if o["ticker"] == "E1-A" and o["side"] == "yes")
    k.books["E1-A"] = {"yes_dollars": [["0.30", "10"]], "no_dollars": [["0.55", "10"]]}
    f = fill(lg, yes_a["order_id"], now + 60, 1, 0.19, "bid", "fa")
    h.on_fill(f)
    assert all(o["status"] == "canceled" for o in lg.orders.values() if o["kind"] == "entry" and o["order_id"] != yes_a["order_id"])
    ex = [c for c in k.created if c["client_order_id"].startswith("h146-x-")]
    assert len(ex) == 1 and ex[0]["book_side"] == "ask" and ex[0]["yes_price_dollars"] == "0.3900" and ex[0]["post_only"]
    h.requote(now + 3600, H + 3600)
    assert not any(o["status"] == "resting" and o["kind"] == "entry" and o.get("event") == "E1" for o in lg.orders.values())
    h.manage_exits(now + 60 + 86400)                                    # 24 h: sell at the bid
    last = k.created[-1]
    assert last["tif"] == "immediate_or_cancel" and last["yes_price_dollars"] == "0.3000"


def test_h146_kill_rules(tmp_path):
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    add_order(lg, "a", "h146", "EV1-A", "yes", 0.40, 1, event="EV1", status="filled")
    fill(lg, "a", T13, 1, 0.40, "bid", "f1")
    add_order(lg, "b", "h146", "EV1-A", "yes", 0.30, 1, kind="exit", event="EV1", status="filled")
    lg.orders["b"]["action"] = "sell"
    fill(lg, "b", T13 + 10, 1, 0.20, "ask", "f2")                         # -0.20
    h.check_kill()
    assert h.kill_reason is None
    add_order(lg, "c", "h146", "EV2-A", "no", 0.90, 2, event="EV2", status="filled")
    fill(lg, "c", T13 + 20, 2, 0.10, "ask", "f3")
    lg.settled["EV2-A"] = 1.0                                             # NO lost: -1.80 on one event
    h.check_kill()
    assert h.kill_reason and "event EV2" in h.kill_reason
    k2, st2, lg2, tr2, sp2, h2 = h146_env(tmp_path / "pt", live=True)
    for i in range(5):
        h2.pt[f"o{i}"] = {"through_ts": T13}
    h2.pt["o0"]["through_ts"] = T13
    add_order(lg2, "o0", "h146", "X-1", "yes", 0.2, 1)
    fill(lg2, "o0", T13, 1, 0.2, "bid", "z")
    h2.check_kill()
    assert h2.kill_reason and "print-throughs" in h2.kill_reason        # 1/5 = 20% < 30%


# ------------------------------------------------------------------ restart reconstruction
def test_restart_reconstructs_from_log_and_kalshi(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    o1 = tr.place("h146", "entry", "E1-A", "E1", "yes", "buy", 0.19, 1, meta={"fair": 0.44})
    o2 = tr.place("h149", "entry", "KXBTCD-26DEC2317-T1", "KXBTCD-26DEC2317", "no", "buy", 0.96, 2)
    tr.cancel(o2["order_id"], "level")
    k.korders[o1["order_id"]].update(status="executed", remaining_count=0, fill_count=1)
    k.kfills = [{"order_id": o1["order_id"], "trade_id": "t9", "count_fp": "1", "yes_price_dollars": "0.19",
                 "book_side": "bid", "fee_cost": "0.0027", "created_time": core.iso(T13)},
                {"order_id": "kbot-other", "trade_id": "t10", "count_fp": "5", "yes_price_dollars": "0.5",
                 "book_side": "bid", "fee_cost": "0", "created_time": core.iso(T13)}]
    k.resting = [{"order_id": "zz", "client_order_id": "h146-orphan", "ticker": "E9-A", "created_time": core.iso(T13)},
                 {"order_id": "kb", "client_order_id": "kbot-123", "ticker": "E8-A", "created_time": core.iso(T13)}]
    # a crash between the create call and the log: an intent with no place, whose order exists on Kalshi
    st.log("intent", coid="h146-lost1", pilot="h146", order_kind="entry", ticker="E5-A", event="E5", side="no",
           action="buy", price=0.3, count=1, meta={})
    k.korders["k99"] = {"order_id": "k99", "client_order_id": "h146-lost1", "ticker": "E5-A", "status": "resting",
                        "remaining_count": 1, "fill_count": 0, "created_time": core.iso(T13)}
    lg2 = Ledger()
    evs, orphans = core.rebuild(st, lg2, k, True)
    assert lg2.orders[o1["order_id"]]["status"] == "filled"
    assert lg2.orders[o2["order_id"]]["status"] == "canceled"
    assert "k99" in lg2.orders and lg2.orders["k99"]["status"] == "resting"
    assert [o["order_id"] for o in orphans] == ["zz"]                    # the kbot order is never touched
    assert len(lg2.fills) == 1
    b = lg2.book("h146")
    assert b["open"]["E1-A"]["n"] == 1 and b["filled_orders"] == 1
    assert lg2.at_risk("h146") == pytest.approx(0.19 + 0.30)


def test_runner_restart_cancels_orphans_and_restores_h149(tmp_path):
    k = FakeKalshi(authed=True)
    k.resting = [{"order_id": "zz", "client_order_id": "h149-orphan", "ticker": "KXBTCD-26DEC2317-T1",
                  "created_time": core.iso(T13)}]
    st = Store(str(tmp_path), mode="live")
    st.log("h149_decision", pilot="h149", event="KXBTCD-26DEC2317", action="place", symbol="BTCUSDT", S0=1.0, K=2.0,
           cancel_level=1.5, close=core.iso(et_at(D, 17)), t_decision=core.iso(T13), ticker="T", replay=False)
    r = R.Runner(str(tmp_path), None, k=k, spot=FakeSpot(), push_enabled=False, flags=lambda fetch=True: (False, False))
    assert r.live is False and "zz" in k.cancelled                     # dry (no LIVE file) but orphans still cancelled
    assert "KXBTCD-26DEC2317" in r.h149.dec
    r.h149.tick(T13 + 10)
    assert k.created == []


def test_runner_modes_and_stop(tmp_path):
    k = FakeKalshi(authed=False)
    r = R.Runner(str(tmp_path / "a"), None, k=k, spot=FakeSpot(), push_enabled=False, flags=lambda fetch=True: (False, True))
    assert r.live is False                                             # no credentials
    k2 = FakeKalshi(authed=True)
    r2 = R.Runner(str(tmp_path / "b"), None, k=k2, spot=FakeSpot(), push_enabled=False, flags=lambda fetch=True: (False, True))
    assert r2.live is True
    r2.tr.place("h146", "entry", "E1-A", "E1", "yes", "buy", 0.2, 1)
    k3 = k2
    k3.resting = []
    r3 = R.Runner(str(tmp_path / "b"), None, k=k3, spot=FakeSpot(), push_enabled=False, flags=lambda fetch=True: (True, True))
    assert r3.tr.stopped and r3.live is False and k3.cancelled == ["k1"]


def test_next_boundary_keeps_h149_window_in_one_run():
    for minute in range(0, 24 * 60, 7):
        s = et_at(D, 0) + minute * 60
        b = R.next_boundary(s)
        assert 20 * 60 <= b - s <= 5 * 3600 + 40 * 60
        assert not (T13 - 300 < b < et_at(D, 17) + 300)


def test_flat_create_response_without_counts_keeps_order_open(tmp_path):
    k, st, lg, tr = env(tmp_path, live=True)
    k.create_order = lambda *a, **kw: {"order_id": "flat1"}                 # V2 create response without counts
    o = tr.place("h146", "entry", "E1-A", "E1", "yes", "buy", 0.30, 1)
    assert o["order_id"] == "flat1" and lg.orders["flat1"]["remaining"] == 1 and lg.at_risk("h146") == pytest.approx(0.30)


# ------------------------------------------------------------------ H146 vs prospective_spec.md (drift items 2, 4, 7)
SPEC_SERIES = ["KXBTCMAXMON", "KXBTCMINMON", "KXETHMAXMON", "KXETHMINMON", "KXBTCMAXY", "KXBTCMINY", "KXETHMAXY",
               "KXETHMINY", "KXBTCY", "KXETHY", "KXBTCPRICE", "KXBTCMAX100", "KXBTCMAX150", "KXBTCMAXW"]


def test_h146_requote_reprices_every_hour_on_small_moves(tmp_path):
    """Drift #2: a 2c fair move (< the old 5c threshold) re-prices the bid at the next hour; an unchanged spec price
    and size keeps the order (queue place)."""
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    k.series_markets["KXBTCMAXMON"] = [h146_market("E1-A", "E1", 0.42, 0.46)]
    k.candles_by = {"E1-A": candles_const(H, 0.42, 0.46)}
    h.requote(now, H)
    first = {(c["book_side"], c["yes_price_dollars"]) for c in k.created}
    assert first == {("bid", "0.1900"), ("ask", "0.6900")}                  # fair 44c: YES 19c, NO 31c
    k.series_markets["KXBTCMAXMON"] = [h146_market("E1-A", "E1", 0.44, 0.48)]
    k.candles_by = {"E1-A": candles_const(H + 3600, 0.44, 0.48)}
    h.requote(now + 3600, H + 3600)                                     # fair 46c (moved 2c): both re-priced
    assert len(k.cancelled) == 2
    resting = sorted((o["side"], o["price"]) for o in lg.open_orders("h146", "entry"))
    assert resting == [("no", 0.29), ("yes", 0.21)]
    n = len(k.created)
    h.requote(now + 7200, H + 7200)                                     # same spec price and size: kept
    assert len(k.created) == n and len(k.cancelled) == 2
    cancels = [e for e in st.events() if e["kind"] == "cancel"]
    assert all("hourly re-quote" in e["reason"] for e in cancels)


def test_h146_reconcile_size_change_and_duplicates(tmp_path):
    """Drift #2: identical price but another size is re-quoted; a second bid on the same market side is cancelled."""
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    add_order(lg, "a", "h146", "E1-A", "yes", 0.19, 0.5, event="E1", ts=T13)
    add_order(lg, "b", "h146", "E1-A", "no", 0.31, 1, event="E1", ts=T13)
    add_order(lg, "c", "h146", "E1-A", "no", 0.31, 1, event="E1", ts=T13 + 1)
    cands = [dict(ticker="E1-A", event="E1", side="yes", price=0.19, fair=0.44, days=30, shard=0, size=1.0),
             dict(ticker="E1-A", event="E1", side="no", price=0.31, fair=0.44, days=30, shard=0, size=1.0)]
    kept = h.reconcile(cands, {"E1-A": 0.44}, None)
    assert kept == {("E1-A", "no")}
    assert lg.orders["a"]["status"] == "canceled" and lg.orders["b"]["status"] == "resting"
    assert lg.orders["c"]["status"] == "canceled"


def test_h146_event_rule_matches_spec(tmp_path):
    """Drift #4: prospective_spec.md quotes both sides of every eligible market (several markets of one event may hold
    bids), and once a market of an event holds a position no bid stays or goes up anywhere in that event."""
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    ms = [h146_market(f"E1-{x}", "E1", 0.42, 0.46) for x in "ABC"] + [h146_market("E2-A", "E2", 0.42, 0.46)]
    k.series_markets["KXBTCMAXMON"] = ms
    k.candles_by = {m["ticker"]: candles_const(H, 0.42, 0.46) for m in ms}
    h.requote(now, H)
    assert sum(1 for o in lg.open_orders("h146", "entry") if o["event"] == "E1") == 6    # 3 markets x 2 sides
    # a position in E1-B (e.g. filled in an earlier run): next hour every E1 bid goes, E2 keeps its bids
    add_order(lg, "p", "h146", "E1-B", "yes", 0.19, 1, event="E1", status="filled")
    lg.orders["p"]["remaining"] = 0
    fill(lg, "p", now - 2 * 86400, 1, 0.19, "bid", "fp")                # > 24 h ago: only the event rule blocks
    h.requote(now + 3600, H + 3600)
    left = lg.open_orders("h146", "entry")
    assert not any(o["event"] == "E1" for o in left) and sum(1 for o in left if o["event"] == "E2") == 2
    q = [e for e in st.events() if e["kind"] == "h146_quote"][-1]
    assert all("open position in event" in v for r in q["markets"] if r["event"] == "E1" for v in r["bids"].values())


def test_h146_series_match_spec_and_shards_configurable(tmp_path, monkeypatch):
    """Drift #7: the runner's series list is the spec's; shards stay {0} by default; allowing shard 2 is one setting,
    and free cash is then checked on each order's own shard."""
    assert sorted(H6.SERIES) == sorted(SPEC_SERIES)
    if not os.environ.get("PILOT_H146_SHARDS"):
        assert H6.ALLOWED_SHARDS == frozenset({0})
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    k.series_markets["KXBTCMAX100"] = [h146_market("KXBTCMAX100-26-T1", "KXBTCMAX100-26", 0.42, 0.46, series="KXBTCMAX100")]
    k.series_markets["KXBTCMAXW"] = [h146_market("KXBTCMAXW-27JAN08-T1", "KXBTCMAXW-27JAN08", 0.42, 0.46, shard=2,
                                                 series="KXBTCMAXW")]
    k.candles_by = {t: candles_const(H, 0.42, 0.46) for t in ("KXBTCMAX100-26-T1", "KXBTCMAXW-27JAN08-T1")}
    monkeypatch.setattr(H6, "ALLOWED_SHARDS", frozenset({0}))
    h.requote(now, H)
    assert {c["ticker"] for c in k.created} == {"KXBTCMAX100-26-T1"}       # shard-2 market skipped
    q = [e for e in st.events() if e["kind"] == "h146_quote"][-1]
    assert q["skipped"]["shard"] == 1
    k2, st2, lg2, tr2, sp2, h2 = h146_env(tmp_path / "s2", live=True)
    k2.series_markets, k2.candles_by = k.series_markets, k.candles_by
    k2.cash = {0: 10.0, 2: 0.10}                                          # shard 2 nearly empty
    monkeypatch.setattr(H6, "ALLOWED_SHARDS", frozenset({0, 2}))
    h2.requote(now, H)
    assert {c["ticker"] for c in k2.created} == {"KXBTCMAX100-26-T1"}
    q2 = [e for e in st2.events() if e["kind"] == "h146_quote"][-1]
    assert q2["skipped"]["shard"] == 0 and q2["eligible_by_shard"] == {"0": 1, "2": 1} and q2["shards"] == [0, 2]
    assert {r["ticker"]: r["shard"] for r in q2["markets"]} == {"KXBTCMAX100-26-T1": 0, "KXBTCMAXW-27JAN08-T1": 2}
    ref = [e for e in st2.events() if e["kind"] == "refused" and e.get("ticker") == "KXBTCMAXW-27JAN08-T1"]
    assert len(ref) == 2 and all("shard 2 free cash" in e["reason"] for e in ref)
    k2.cash = {0: 10.0, 2: 10.0}
    h2.requote(now + 3600, H + 3600)
    assert any(c["ticker"] == "KXBTCMAXW-27JAN08-T1" for c in k2.created)


# ------------------------------------------------------------------ H146 approved deviations (size, veto, cap, quote)
def test_h146_size_is_the_approved_proposal_size():
    """pilot_proposal.md (approved): "1 contract per fill, or fractional (0.5) when the price is > 60c". The spec
    scores 1 contract; the proposal's size is kept as an approved deviation."""
    assert H6.HALF_SIZE_ABOVE == 0.60
    assert H6.size_for(0.10) == 1.0 and H6.size_for(0.60) == 1.0 and H6.size_for(0.61) == 0.5 and H6.size_for(0.85) == 0.5


def test_h146_dvol_veto_kept_as_approved(tmp_path):
    """pilot_proposal.md (approved): skip a side when the model puts its fair below the bid + 5c. The veto stays on."""
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    # KXBTCMAXMON touch market far above spot: model P(YES) ~ 0, so the YES bid (19c) is vetoed, NO (31c) is not
    k.series_markets["KXBTCMAXMON"] = [h146_market("E1-A", "E1", 0.42, 0.46, fl=500000.0)]
    k.candles_by = {"E1-A": candles_const(H, 0.42, 0.46)}
    sp.dv = {"BTC": 0.5, "ETH": 0.6}
    h.requote(now, H)
    assert {c["book_side"] for c in k.created} == {"ask"}                   # NO only
    q = [e for e in st.events() if e["kind"] == "h146_quote"][-1]
    assert "vetoed" in q["markets"][0]["bids"]["yes"]


def test_h146_cap_order_and_cap_note(tmp_path):
    """The $5 cap stays; the spec defines no priority, so candidates are kept longest-dated first, then cheaper, and
    each bid left out by the cap is noted in its quote row (so the paper check counts it as the approved cap)."""
    assert core.CAP["h146"] == 5.00
    cs = [dict(days=5, price=0.20), dict(days=30, price=0.40), dict(days=30, price=0.15)]
    assert [(c["days"], c["price"]) for c in sorted(cs, key=H6.cap_key)] == [(30, 0.15), (30, 0.40), (5, 0.20)]
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    ms = [h146_market(f"E{i}-A", f"E{i}", 0.48, 0.52, days=10 + i) for i in range(12)]
    k.series_markets["KXBTCMAXMON"] = ms
    k.candles_by = {m["ticker"]: candles_const(H, 0.48, 0.52) for m in ms}
    h.requote(now, H)                                                    # 24 bids x 25c = $6: 20 fit
    placed = {c["ticker"] for c in k.created}
    assert len(k.created) == 20 and "E0-A" not in placed and "E1-A" not in placed   # the two shortest-dated left out
    q = [e for e in st.events() if e["kind"] == "h146_quote"][-1]
    assert q["not_placed_cap"] == 4 and q["cap_order"] == H6.CAP_ORDER
    capped = [(r["ticker"], s) for r in q["markets"] for s, v in r["bids"].items() if "not placed: $5.00 cap" in v]
    assert sorted(capped) == [("E0-A", "no"), ("E0-A", "yes"), ("E1-A", "no"), ("E1-A", "yes")]


def test_h146_logs_candle_mid_next_to_live_book(tmp_path):
    """Accepted deviation: hour H is priced off the live book; the row also logs the hour-H candle mid and the fair it
    would give (when that candle is already out), so the paper check can measure the gap. No L2 download."""
    k, st, lg, tr, sp, h = h146_env(tmp_path, live=True)
    now = T13 + 120
    H = int(now // 3600) * 3600
    k.series_markets["KXBTCMAXMON"] = [h146_market("E1-A", "E1", 0.50, 0.54), h146_market("E2-A", "E2", 0.42, 0.46)]
    k.candles_by = {"E1-A": candles_const(H, 0.42, 0.46) + [{"end_period_ts": H, "yes_bid": {"close_dollars": "0.48"},
                                                              "yes_ask": {"close_dollars": "0.52"}}],
                    "E2-A": candles_const(H, 0.42, 0.46)}                 # hour-H candle not out yet
    h.requote(now, H)
    rows = {r["ticker"]: r for r in [e for e in st.events() if e["kind"] == "h146_quote"][-1]["markets"]}
    assert rows["E1-A"]["mids"][-1] == pytest.approx(0.52) and rows["E1-A"]["candle_mid_h"] == pytest.approx(0.50)
    assert rows["E1-A"]["fair"] == pytest.approx(0.44) and rows["E1-A"]["fair_candle"] == pytest.approx(0.44)
    assert rows["E2-A"]["candle_mid_h"] is None and rows["E2-A"]["fair_candle"] is None


def test_h146_pilot_workflow_sets_shards_0_and_2():
    """2026-12-30: shard 0 emptied; the workflow runs the dry H146 runner on shards 0 and 2 (kalshi-edge H146
    shadow/spec.md amendment)."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    wf = open(os.path.join(root, ".github", "workflows", "pilot.yml")).read()
    assert wf.count('PILOT_H146_SHARDS: "0,2"') == 1


def test_h146_quotes_each_hour_once_across_a_handover(tmp_path):
    """2026-12-31: every new run re-quoted the hour the old run had already quoted (03:00 UTC quoted at 03:01 and again
    at 03:30 by the next run; 21 duplicates, counted as late quotes). The new run restores the last quoted hour from
    the log and next quotes at H + 1 h + 1 min."""
    H = int(T13 // 3600) * 3600
    st = Store(str(tmp_path), mode="dry")
    st.log("h146_quote", pilot="h146", hour=core.iso(H), ts=H + 70)
    st.log("h146_quote", pilot="h146", hour=core.iso(H - 3600), ts=H - 3600 + 70)      # order in the log does not matter
    st.log("h146_quote", pilot="h149", hour=core.iso(H + 3600), ts=H + 70)             # other pilot: ignored
    k = FakeKalshi(authed=False)
    r = R.Runner(str(tmp_path), None, k=k, spot=FakeSpot(), push_enabled=False, flags=lambda fetch=True: (False, False))
    assert r.h146.last_hour == H
    calls = []
    r.h146.requote = lambda now, hour: calls.append(hour)
    r.h146.printthrough = lambda now: None
    r.h146.tick(H + 1800)                                  # hand-over at H + 30 min: hour H already quoted
    assert calls == []
    r.h146.tick(H + 3600 + 30)                             # next hour, candle not closed yet
    assert calls == []
    r.h146.tick(H + 3600 + 61)
    r.h146.tick(H + 3600 + 120)                            # idempotent within the hour
    assert calls == [H + 3600]


def test_h146_new_run_quotes_an_unquoted_hour_at_once(tmp_path):
    """If the old run died before quoting the current hour, the new run quotes it on its first tick."""
    H = int(T13 // 3600) * 3600
    k, st, lg, tr, sp, h = h146_env(tmp_path)
    st.log("h146_quote", pilot="h146", hour=core.iso(H - 3600), ts=H - 3600 + 70)
    h.restore(st.events())
    calls = []
    h.requote = lambda now, hour: calls.append(hour)
    h.printthrough = lambda now: None
    h.tick(H + 1500)
    assert calls == [H]
    h2 = H6.H146(k, sp, lg, tr, st, live_reads=False)      # empty log: first tick quotes (as before)
    h2.requote, h2.printthrough = (lambda now, hour: calls.append(("fresh", hour))), (lambda now: None)
    h2.restore([])
    h2.tick(H + 61)
    assert calls[-1] == ("fresh", H)


def test_chain_boundaries_fall_mid_hour():
    """No hand-over lands next to a whole hour, so the next run is up long before the H146 quote at H + 1 min."""
    assert all(m in (10, 30) for _, m in R.BOUNDARIES_ET)
    for minute in range(0, 24 * 60, 5):
        b = R.next_boundary(et_at(D, 0) + minute * 60)
        assert 10 * 60 <= b % 3600 <= 50 * 60
