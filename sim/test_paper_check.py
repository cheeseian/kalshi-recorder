"""Synthetic checks of the daily paper check: python -m pytest -q sim/test_paper_check.py"""
import datetime as dt
import gzip
import json
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_check as P  # noqa: E402

D = dt.date(2026, 12, 28)                       # a Monday in the Christmas week (W/H for H161)
T = P.close_ts(D)
t = T - 4 * 3600


def bars_flat(S=100.0, vol=0.001, hi_at=None, hi=None):
    """1,441+ alternating bars ending at t, then 4 h after t (high spike at hi_at)."""
    out = []
    start = t - 1445 * 60
    k = 0
    while start + 60 * k <= T:
        bt = start + 60 * k
        c = S * (1 + vol) if k % 2 else S
        h = c
        if hi_at is not None and bt == hi_at:
            h = hi
        out.append({"t": bt, "h": h, "c": c})
        k += 1
    return out


def markets(strikes, series="KXBTCD"):
    ev = P.event_ticker(series, D)
    return [{"ticker": f"{ev}-T{s}", "strike_type": "greater", "floor_strike": s} for s in strikes]


def test_event_ticker_close_and_day_class():
    assert P.event_ticker("KXBTCD", D) == "KXBTCD-26DEC2817"
    assert P.iso(T) == "2026-12-28T22:00:00Z"
    assert P.day_class(D) == "wh"
    assert P.day_class(dt.date(2027, 1, 2)) == "wh"          # Saturday
    assert P.day_class(dt.date(2027, 1, 5)) == "weekday"
    assert P.day_class(dt.date(2027, 1, 18)) == "wh"         # MLK day (NYSE closed)


def test_decision_matches_frozen_formula():
    bars = bars_flat()
    S0, sd = P.decision(bars, t)
    assert S0 == bars[[b["t"] + 60 for b in bars].index(t)]["c"]
    r = math.log(1.001)
    assert sd == pytest.approx(r * math.sqrt(240), rel=1e-9)
    gap = [b for b in bars if not (t - 1500 * 60 < b["t"] < t - 1400 * 60)]
    assert P.decision([b for b in bars if b["t"] + 60 <= t - 600], t) is None      # last bar too old
    assert P.decision(gap[:5], t) is None


def test_far_strike_cancel_quote_and_prices():
    assert P.far_strike([100, 102, 104], 100, 0.01) == 102
    assert P.far_strike([100, 101], 100, 0.01) is None
    bars = bars_flat(hi_at=t + 3600, hi=103)
    assert P.cancel_time(bars, t, 100, 104, T) == t + 3600 + 62
    assert P.cancel_time(bars_flat(), t, 100, 104, T) == T
    cs = [{"end_period_ts": t - 1900, "yes_bid": {"close_dollars": "0.10"}, "yes_ask": {"close_dollars": "0.20"}},
          {"end_period_ts": t - 60, "yes_bid": {"close_dollars": "0.02"}, "yes_ask": {"close_dollars": "0.05"}},
          {"end_period_ts": t + 60, "yes_bid": {"close_dollars": "0.30"}, "yes_ask": {"close_dollars": "0.40"}}]
    assert P.quote(cs, t) == (0.02, 0.05)
    assert P.quote(cs[:1], t) is None
    assert P.no_bid((0.02, 0.05)) == 0.96                     # NO spread 3c -> +1c
    assert P.no_bid((0.01, 0.02)) == 0.98
    assert P.no_bid((None, 0.03)) == 0.98                     # no YES bid: NO ask 1
    assert P.no_bid((0.50, 0.55)) is None                     # q 0.46 < 0.50
    assert P.yes_bid((0.02, 0.05)) == 0.03


def test_pt_fills_rule():
    q = 0.96                                                   # fills need YES-taker print at yes >= 0.05
    trs = [(t + 0.5, 0.06, 5, "yes"),                         # before t + 1 s
           (t + 10, 0.04, 50, "yes"),                         # at 1 - q: never fills
           (t + 20, 0.05, 4, "no"),                           # wrong taker
           (t + 30, 0.05, 4, "yes"), (t + 40, 0.07, 9, "yes"), (t + 50, 0.09, 9, "yes")]
    assert P.pt_fills(trs, t, T, "no", q) == [(t + 30, 4), (t + 40, 6)]
    assert P.pt_fills(trs, t, t + 35, "no", q) == [(t + 30, 4)]
    assert P.pt_fills(trs, t, T, "no", q, 1.0) == [(t + 30, 1)]
    assert P.pt_fills([(t + 5, 0.01, 3, "no")], t, T, "yes", 0.03) == [(t + 5, 3)]


def test_h149_order_end_to_end_and_sealed():
    bars = bars_flat()
    S0, sd = P.decision(bars, t)
    kst = S0 * math.exp(1.5 * sd)
    ms = markets([round(kst - 1, 2), round(kst + 1, 2), round(kst + 3, 2)])
    r = P.h149_order("KXBTCD", D, ms, bars)
    assert r["action"] == "pending_quote" and r["K"] == round(kst + 1, 2) and not r["cancelled"]
    r = P.h149_price(r, (0.01, 0.03))
    assert r["action"] == "place" and r["q"] == 0.98 and r["size"] == 10
    r = P.h149_fills(r, [(t + 100, 0.03, 3, "yes"), (t + 200, 0.02, 100, "yes")])
    assert r["fills"] == 3 and r["fills_1ct"] == 1 and r["fill_prints"] == 1
    pub = P.public_row(dict(r, result="yes", pnl=1.0))
    assert "result" not in pub and "pnl" not in pub and "fill_times" not in pub
    P.assert_sealed(pub)
    with pytest.raises(AssertionError):
        P.assert_sealed({"result": "no"})
    assert P.h149_order("KXBTCD", D, [], bars)["reason"] == "no markets"
    assert P.h149_order("KXBTCD", D, ms, bars[:10])["reason"] == "spot gap"


def test_h149_update_with_injected_fetch_and_summary(tmp_path):
    bars = bars_flat()
    S0, sd = P.decision(bars, t)
    kst = S0 * math.exp(1.5 * sd)
    calls = {"trades": 0}

    def mk(ev):
        return [{"ticker": f"{ev}-T{round(kst + 1, 2)}", "strike_type": "greater", "floor_strike": round(kst + 1, 2)}]

    def trades(tk, a, b):
        calls["trades"] += 1
        return [(t + 100, 0.03, 12, "yes")]

    fetch = dict(markets=mk, klines=lambda s, a, b: bars, settled=lambda tk: True, trades=trades,
                 candles=lambda s, tk, a, b: [{"end_period_ts": t, "yes_bid": {"close_dollars": "0.01"},
                                               "yes_ask": {"close_dollars": "0.03"}}])
    st = {}
    old = P.H149_FIRST
    P.H149_FIRST = D
    try:
        rows = P.h149_update(st, T + 3600, None, str(tmp_path), False, fetch)
        assert set(rows) == {"KXBTCD-26DEC2817", "KXETHD-26DEC2817"}
        assert all(r["fills"] == 10 for r in rows.values())
        P.h149_update(st, T + 7200, None, str(tmp_path), False, fetch)        # idempotent: nothing re-fetched
        assert calls["trades"] == 2
        sm = P.h149_summary(rows, T + 3600)
        assert sm["fill_dates"] == 1 and sm["fill_contracts"] == 20 and sm["h161"]["classes"]["wh"]["fill_dates"] == 1
        assert sm["at_risk_max_spec"] == pytest.approx(19.6)
        P.assert_sealed(sm)
    finally:
        P.H149_FIRST = old


def _msg(rx, ty, **msg):
    return json.dumps({"rx": int(rx * 1e9), "m": {"type": ty, "msg": msg}})


def test_l2order_queue_and_sweeps(tmp_path):
    tk = "KXBTCD-26DEC2817-T101"
    q = 0.96
    pt_time = t + 600
    lines = [
        _msg(t - 100, "orderbook_snapshot", market_ticker=tk, yes_dollars_fp=[["0.0300", "10"]],
             no_dollars_fp=[["0.9500", "50"], ["0.9600", "30"]]),
        _msg(t + 300, "trade", market_ticker=tk, yes_price_dollars="0.0400", count_fp="25", taker_side="yes", ts_ms=(t + 300) * 1000),
        _msg(t + 301, "orderbook_delta", market_ticker=tk, side="no", price_dollars="0.9600", delta_fp="-25"),
        _msg(pt_time, "trade", market_ticker=tk, yes_price_dollars="0.0500", count_fp="6", taker_side="yes", ts_ms=pt_time * 1000),
        _msg(pt_time + 0.1, "orderbook_delta", market_ticker=tk, side="no", price_dollars="0.9600", delta_fp="-5"),
        _msg(t + 900, "trade", market_ticker=tk, yes_price_dollars="0.0400", count_fp="40", taker_side="yes", ts_ms=(t + 900) * 1000),
        _msg(t + 1000, "trade", market_ticker="OTHER", yes_price_dollars="0.0400", count_fp="999", taker_side="yes", ts_ms=0),
        _msg(T + 100, "trade", market_ticker=tk, yes_price_dollars="0.0400", count_fp="999", taker_side="yes", ts_ms=(T + 100) * 1000),
    ]
    fn = tmp_path / "ladder5pm_l2_20261228T2300_1.jsonl.gz"
    with gzip.open(fn, "wt") as f:
        f.write("\n".join(lines) + "\n")
    o = P.L2Order(tk, t, T, q, [pt_time])
    P.scan_asset(str(fn), [o])
    r = o.result()
    assert r["recorded"] and r["joined"] and r["queue_ahead"] == 30 and r["improved"] is False
    assert r["at_level"] == 65 and r["through"] == 6
    assert r["queue_fills"] == 10                            # min(10, 6 + (65 - 30))
    assert r["sweeps_checked"] == 1 and r["sweeps_confirmed"] == 1
    assert r["covered_min"] == pytest.approx((T - (t + 1)) / 60, abs=0.2)

    o2 = P.L2Order(tk, t, T, 0.97, [])                       # improves the 0.96 best NO bid -> queue ahead 0
    P.scan_asset(str(fn), [o2])
    assert o2.result()["improved"] is True and o2.result()["queue_ahead"] == 0
    o3 = P.L2Order("KXBTCD-26DEC2817-T999", t, T, q, [])
    P.scan_asset(str(fn), [o3])
    assert o3.result()["recorded"] is False and o3.result()["queue_fills"] is None


def test_l2_gap_stops_coverage(tmp_path):
    tk = "KXETHD-26DEC2817-T2000"
    lines = [_msg(t - 10, "orderbook_snapshot", market_ticker=tk, yes_dollars_fp=[], no_dollars_fp=[["0.9800", "5"]]),
             json.dumps({"rx": int((t + 60) * 1e9), "m": {"type": "seq_gap", "msg": {}}}),
             _msg(t + 120, "trade", market_ticker=tk, yes_price_dollars="0.0300", count_fp="7", taker_side="yes", ts_ms=(t + 120) * 1000)]
    fn = tmp_path / "a.jsonl.gz"
    with gzip.open(fn, "wt") as f:
        f.write("\n".join(lines) + "\n")
    o = P.L2Order(tk, t, T, 0.98, [])
    P.scan_asset(str(fn), [o])
    r = o.result()
    assert r["through"] == 0 and r["covered_min"] == pytest.approx(59 / 60, abs=0.05)


def test_asset_stamp_and_runs():
    end, run = P.asset_stamp("ladder5pm_l2_20261228T2315_555.jsonl.gz")
    assert P.iso(end) == "2026-12-28T23:15:00Z" and run == "555"
    row = {"t": P.iso(t), "cancel_ts": P.iso(T)}
    assets = [dict(end=T + 4500, run="555", kind="cryptoshort-l2-", name="c"), dict(end=T + 4500, run="555", kind="ladder5pm-l2-", name="l"),
              dict(end=t - 60, run="554", kind="ladder5pm-l2-", name="old"), dict(end=T + 9 * 3600, run="556", kind="ladder5pm-l2-", name="new")]
    runs = P.l2_runs_for(row, assets)
    assert list(runs) == ["555"] and [a["name"] for a in runs["555"]] == ["l", "c"]


def _dec(ev, **kw):
    base = dict(pilot="h149", kind="h149_decision", event=ev, ts=P.iso(t + 6), t=t + 6, action="place", S0=100.0, sd=0.01,
                K=102.0, ticker=f"{ev}-T102", cancel_level=101.0, q=0.98, size=2.0, quote_source="live orderbook",
                yes_bid=0.01, yes_ask=0.02)
    base.update(kw)
    return base


def test_h149_drift_items():
    ev = "KXBTCD-26DEC2817"
    spec = dict(date=D.isoformat(), series="KXBTCD", event=ev, t=P.iso(t), action="place", S0=100.0, sd=0.01, K=102.0,
                ticker=f"{ev}-T102", cancel_level=101.0, q=0.98, yes_bid=0.01, yes_ask=0.02, cancelled=True,
                cancel_ts=P.iso(t + 3662), settled=True)
    clean = P.h149_drift({ev: spec}, [_dec(ev), dict(pilot="h149", kind="h149_level_hit", event=ev, t=t + 3650)])
    assert sorted(d["item"] for d in clean) == ["quote_source", "size_known"]
    bad = P.h149_drift({ev: spec}, [_dec(ev, ts=P.iso(t + 200), q=0.97, K=104.0, ticker=f"{ev}-T104", cancel_level=102.0,
                                         sd=0.0101, yes_ask=0.03)])
    items = {d["item"] for d in bad}
    assert {"timing", "price", "strike", "cancel_level", "sd", "cancel_time"} <= items
    assert P.h149_drift({ev: spec}, [])[0]["item"] == "missing_decision"
    late_cancel = P.h149_drift({ev: spec}, [_dec(ev), dict(pilot="h149", kind="h149_level_hit", event=ev, t=t + 4000)])
    assert any(d["item"] == "cancel_time" for d in late_cancel)


def _quote(hour, markets, cap=0, ts=None):
    return dict(pilot="h146", kind="h146_quote", mode="dry", hour=P.iso(hour), ts=P.iso(ts or hour + 70), t=ts or hour + 70,
                markets=markets, not_placed_cap=cap, skipped={"shard": 3, "book": 1}, n_universe=10, n_eligible=len(markets))


def _place(oid, tk, ev, side, price, n=1.0, at=0):
    return dict(pilot="h146", kind="place", mode="dry", order_kind="entry", order_id=oid, ticker=tk, event=ev, side=side,
                price=price, count=n, t=at)


def test_h146_drift_counts():
    H = 1798300800.0                                       # a whole hour
    ev = "KXBTCY-27JAN0100"
    m1 = dict(ticker=f"{ev}-B1", event=ev, days=7.0, fair=0.40, mids=[0.4] * 6, bids={"yes": "0.15 (model)", "no": "0.35 (model)"})
    m2 = dict(ticker=f"{ev}-B2", event=ev, days=7.0, fair=0.02, mids=[0.02, None, None, 0.02, 0.02, 0.02],
              bids={"yes": "below 10c", "no": "0.73 vetoed (model 0.70 < bid + 5c)"})
    evs = [_place("a", m1["ticker"], ev, "yes", 0.15, at=H + 60), _place("b", m1["ticker"], ev, "no", 0.35, at=H + 60),
           _quote(H, [m1, m2]),
           # next hour: fair moved 3c, pilot keeps the old prices (5c rule); spec wants 0.18 / 0.32
           _quote(H + 3600, [dict(m1, fair=0.43, mids=[0.43] * 6), m2]),
           _place("c", f"{ev}-B3", ev, "no", 0.62, n=0.5, at=H + 7260),
           _quote(H + 7200, [dict(m1, fair=0.43, mids=[0.43] * 6), m2, dict(ticker=f"{ev}-B3", event=ev, days=7, fair=0.13,
                                                                                    mids=[0.1, 0.13, 0.2], bids={})], cap=2)]
    c, ex = P.h146_drift(evs)
    assert c["quotes"] == 3 and c["fair_mismatch"] == 0 and c["approved_veto"] == 3
    assert c["stale_price"] == 4 and c["size_not_1"] == 0 and c["approved_half_size"] == 1 and c["max_bids_per_event"] == 3
    assert c["approved_cap"] == 0 and c["extra"] == 0
    assert "missing_veto" not in c and "missing_cap" not in c          # approved deviations are not drift
    assert P.spec_bids(0.40) == {"yes": 0.15, "no": 0.35} and P.spec_bids(0.02)["yes"] is None
    c3, _ = P.h146_drift([_quote(H, [dict(m2, bids={"no": "0.73 (model unavailable: no veto)"})], cap=1)])
    assert c3["approved_veto"] == 0 and c3["approved_cap"] == 1
    c2, _ = P.h146_drift([_quote(H, [dict(m1, fair=0.30)]), _quote(H + 3 * 3600, [m1])])
    assert c2["fair_mismatch"] == 1 and c2["missing_hours"] == 2 and c2["missing_other"] == 3


def test_h146_quote_timing_late_and_duplicate_by_day():
    H = 1798300800.0                                       # a whole hour
    m = dict(ticker="X-B1", event="X", days=7.0, fair=0.40, mids=[0.4] * 6, bids={})
    evs = [_quote(H, [m]), _quote(H, [m], ts=H + 1830),    # hand-over: same hour quoted again 30 min late
           _quote(H + 3600, [m]), _quote(H + 7200, [m], ts=H + 7200 + 700)]   # unquoted hour quoted late (once)
    c, ex = P.h146_drift(evs)
    assert c["quotes"] == 4 and c["duplicate_quotes"] == 1 and c["late_quotes"] == 2 and c["missing_hours"] == 0
    day = P.iso(H)[:10]
    assert c["quote_timing_by_day"] == {day: dict(quotes=4, late=2, duplicate=1)}
    assert ex["duplicate_quotes"] == [f"{P.iso(H)} quoted again at {P.iso(H + 1830)}"]


def test_h146_approved_deviations_not_drift():
    """Approved deviations (pilot proposal): 0.5 above 60c, the DVOL veto and the $5 cap are counted under approved_*,
    a size the proposal does not allow stays drift; the runner's cap note is used when the quote carries cap_order;
    the live-vs-candle quote gap is measured from candle_mid_h / fair_candle."""
    H = 1798300800.0
    ev = "KXBTCY-27JAN0100"
    m1 = dict(ticker=f"{ev}-B1", event=ev, days=7.0, fair=0.40, mids=[0.4] * 5 + [0.41], candle_mid_h=0.39, fair_candle=0.40,
              bids={"yes": "0.15 (model 0.3) not placed: $5.00 cap", "no": "0.35 (model 0.6)"})
    m2 = dict(ticker=f"{ev}-B2", event=ev, days=7.0, fair=0.13, mids=[0.13] * 6, candle_mid_h=0.13, fair_candle=0.13,
              bids={"yes": "below 10c", "no": "0.62 (model 0.8)"})
    m3 = dict(ticker=f"{ev}-B3", event=ev, days=7.0, fair=0.449, mids=[0.449] * 6, candle_mid_h=0.46, fair_candle=0.451,
              bids={"yes": "0.19 (model 0.5)", "no": "0.30 (model 0.5)"})
    q = dict(_quote(H, [m1, m2, m3], cap=1), cap_order="longest-dated first, then cheaper")
    evs = [_place("b", m1["ticker"], ev, "no", 0.35, at=H + 60), _place("c", m2["ticker"], ev, "no", 0.62, n=0.5, at=H + 60),
           _place("d", m2["ticker"], ev, "no", 0.62, n=0.25, at=H + 61), q]
    c, ex = P.h146_drift(evs)
    assert c["approved_half_size"] == 1 and c["size_not_1"] == 1          # 0.25 is not in the proposal: still drift
    # m1 YES is the cap miss (note); m3's two missing bids have no cap note -> missing_other, not cap
    assert c["approved_cap"] == 1 and c["missing_other"] == 2
    assert c["approved_cap_per_hour_mean"] == 1 and c["approved_cap_per_hour_max"] == 1
    assert c["approved_quote_gap_rows"] == 3 and c["approved_quote_gap_differ"] == 2
    assert c["approved_quote_gap_max_c"] == pytest.approx(2.0, abs=0.01)
    assert c["approved_quote_gap_bid_changes"] == 2 and "approved_quote_gap" in ex   # 0.449 -> 0.451: YES 19->20c, NO 30->29c
    # an old-style quote (no cap_order): any missing bid in an hour with cap misses counts as cap, as before
    c_old, _ = P.h146_drift([_place("b", m1["ticker"], ev, "no", 0.35, at=H + 60), _quote(H, [m1, m3], cap=1)])
    assert c_old["approved_cap"] == 3 and c_old["missing_other"] == 0


def test_runway_and_daily_upsert(tmp_path):
    now = T
    ms = {"KXBTCY": [{"close_time": P.iso(now + 8 * 86400), "exchange_index": 0},
                     {"close_time": P.iso(now + 1 * 86400), "exchange_index": 0}],
          "KXBTCMAXMON": [{"close_time": P.iso(now + 30 * 86400), "exchange_index": 1}],
          "KXBTCMAX100": [{"close_time": P.iso(now + 300 * 86400), "exchange_index": 0}],
          "KXBTCMAXW": [{"close_time": P.iso(now + 10 * 86400), "exchange_index": 2}]}
    rw = P.h146_runway(now, fetch=lambda s: ms.get(s, []))
    # KXBTCMAX100/150/MAXW are pilot series since 2026-12-25: none is spec-only any more
    assert rw["eligible_shard0"] == 2 and rw["eligible_other_shards"] == 2 and rw["eligible_not_in_pilot_series"] == 0
    assert rw["last_shard0_eligible"] == P.iso(now + 297 * 86400)
    # per-shard counts (amendment 2026-12-30: the paper copies cover shards 0 and 2)
    assert rw["eligible_by_shard"] == {"0": 2, "1": 1, "2": 1}
    assert rw["eligible_paper_shards"] == 3 and rw["last_paper_eligible"] == P.iso(now + 297 * 86400)
    only2 = {"KXBTCPRICE": [{"close_time": P.iso(now + 20 * 86400), "exchange_index": 2}]}
    rw2 = P.h146_runway(now, fetch=lambda s: only2.get(s, []))
    assert rw2["eligible_shard0"] == 0 and rw2["eligible_paper_shards"] == 1 and rw2["eligible_by_shard"] == {"2": 1}
    p = str(tmp_path / "daily.jsonl")
    P.upsert_daily(p, {"day": "2026-12-24", "x": 1})
    P.upsert_daily(p, {"day": "2026-12-25", "x": 1})
    P.upsert_daily(p, {"day": "2026-12-24", "x": 2})
    rows = [json.loads(x) for x in open(p)]
    assert [(r["day"], r["x"]) for r in rows] == [("2026-12-24", 2), ("2026-12-25", 1)]
