"""Synthetic checks of the H146 shadow's queue and exit mechanics: python -m pytest -q sim/test_h146_shadow.py"""
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h146_shadow as H  # noqa: E402

T0 = H.START_T + 100
TK, EV = "KXBTCY-27JAN0100-B47500", "KXBTCY-27JAN0100"
TK2 = "KXBTCY-27JAN0100-B42500"


def snap(t, tk, yes, no):
    return {"rx": int(t * 1e9), "m": {"type": "orderbook_snapshot", "msg": {"market_ticker": tk,
            "yes_dollars_fp": [[f"{p:.4f}", f"{q:.2f}"] for p, q in yes], "no_dollars_fp": [[f"{p:.4f}", f"{q:.2f}"] for p, q in no]}}}


def trade(t, tk, yp, n, taker):
    return {"rx": int(t * 1e9), "m": {"type": "trade", "msg": {"market_ticker": tk, "yes_price_dollars": f"{yp:.4f}",
            "count_fp": f"{n:.2f}", "taker_side": taker}}}


def delta(t, tk, side, p, d):
    return {"rx": int(t * 1e9), "m": {"type": "orderbook_delta", "msg": {"market_ticker": tk, "side": side,
            "price_dollars": f"{p:.4f}", "delta_fp": f"{d:.2f}"}}}


def place(t, oid, tk, side, price, n=1.0):
    return {"t": t, "kind": "place", "order_id": oid, "ticker": tk, "event": EV, "side": side, "price": price, "count": n}


def quote(t, fairs):
    return {"t": t, "kind": "h146_quote", "hour": H.iso(t), "n_universe": 2, "n_eligible": 2,
            "markets": [{"ticker": k, "event": EV, "fair": v, "days": 8} for k, v in fairs.items()]}


def run(tmp_path, msgs, dry):
    fn = tmp_path / "cryptolong_l2_20261224T0000_1.jsonl.gz"
    with gzip.open(fn, "wt") as f:
        for m in msgs:
            f.write(json.dumps(m) + "\n")
    st = H.new_state()
    log = []
    sh = H.Shadow(st, lambda k, **kw: log.append((k, kw)))
    for tk in (TK, TK2):
        st["markets"][tk] = {"event": EV, "close_ts": T0 + 30 * 86400, "fetched": 1e12}
    H.run_asset(sh, str(fn), dry, H.last_rx(str(fn)))
    return st, log


def test_queue_then_fill_and_exit(tmp_path):
    msgs = [snap(T0, TK, [(0.15, 10), (0.30, 5)], [(0.55, 5)]),          # YES bid 15c x10 ahead; ask 45c
            trade(T0 + 10, TK, 0.15, 6, "no"),                          # 6 of the 10 ahead
            trade(T0 + 20, TK, 0.15, 4.5, "no"),                        # clears the queue, 0.5 to us
            trade(T0 + 30, TK, 0.14, 3, "no"),                          # through: fills the rest
            trade(T0 + 40, TK, 0.50, 1, "no"),                          # above our bid: no effect
            trade(T0 + 3700, TK, 0.40, 1, "yes"),                       # exit offer at 40c lifted (fair 45 - 5)
            snap(T0 + 3800, TK, [(0.30, 1)], [(0.55, 1)])]
    dry = [quote(T0 + 1, {TK: 0.45}), place(T0 + 1, "a", TK, "yes", 0.15)]
    st, log = run(tmp_path, msgs, dry)
    fills = [kw for k, kw in log if k == "entry_fill"]
    assert [round(f["n"], 2) for f in fills] == [0.5, 0.5]
    assert fills[0]["ahead0"] == 10
    trips = st["trips"]
    assert len(trips) == 1 and trips[0]["exit"] == 0.40
    fee = 2 * H.maker_fee(0.15, 0.5) + H.maker_fee(0.40, 1.0)
    assert abs(trips[0]["pnl"] - (0.40 - 0.15 - fee)) < 1e-9


def test_sibling_cancel_cap_and_block(tmp_path):
    msgs = [snap(T0, TK, [(0.15, 0)], [(0.55, 5)]), snap(T0, TK2, [(0.20, 0)], [(0.30, 5)]),
            trade(T0 + 10, TK, 0.10, 5, "no"),                          # through our 15c: fill
            trade(T0 + 10.5, TK2, 0.10, 5, "no"),                       # same second sweep: sibling still live
            trade(T0 + 20, TK2, 0.10, 5, "no")]                         # sibling cancelled by now
    dry = [place(T0 + 1, "a", TK, "yes", 0.15), place(T0 + 1, "b", TK2, "yes", 0.20, 2.0),
           place(T0 + 2, "c", TK2, "no", 0.69, 7.0)]                    # breaks the $5 cap
    st, log = run(tmp_path, msgs, dry)
    fills = [kw for k, kw in log if k == "entry_fill"]
    assert [f["order"] for f in fills] == ["a", "b"]
    assert list(st["skipped"].values()) == [{"cap $5": 1}]
    assert {p["ticker"] for p in st["positions"].values()} == {TK, TK2}


def test_gap_rejoin_and_24h_exit(tmp_path):
    msgs = [snap(T0, TK, [(0.15, 10)], [(0.55, 5)]),
            {"rx": int((T0 + 5) * 1e9), "m": {"type": "seq_gap", "sid": 1}},
            trade(T0 + 6, TK, 0.10, 5, "no"),                           # uncovered: ignored
            snap(T0 + 7, TK, [(0.15, 2)], [(0.55, 5)]),                 # only 2 shown now: re-join behind 2
            trade(T0 + 8, TK, 0.15, 2.5, "no"),                         # 0.5 to us
            delta(T0 + 9, TK, "no", 0.55, 1),
            {"rx": int((T0 + 86400) * 1e9), "m": {"type": "seq_gap", "sid": 1}},
            snap(T0 + 86400 + 100, TK, [(0.12, 3)], [(0.55, 5)]),       # 24 h later: sell at the 12c bid
            delta(T0 + 86400 + 200, TK, "no", 0.55, 1)]
    dry = [place(T0 + 1, "a", TK, "yes", 0.15)]
    st, log = run(tmp_path, msgs, dry)
    tr = st["trips"]
    assert len(tr) == 1 and tr[0]["exit_how"] == "24 h at bid" and tr[0]["n"] == 0.5
    assert abs(tr[0]["pnl"] - (0.12 * 0.5 - H.taker_fee(0.12, 0.5) - 0.15 * 0.5 - H.maker_fee(0.15, 0.5))) < 1e-9


def test_shard_carried_to_fills_trips_and_summary(tmp_path):
    """Amendment 2026-12-30: the paper copies cover shards 0 and 2; fills and trips keep their shard and the summary
    splits eligible markets and fill/trip counts by shard."""
    msgs = [snap(T0, TK, [(0.15, 0)], [(0.55, 5)]),
            trade(T0 + 10, TK, 0.10, 5, "no"),                          # through our 15c: fill
            trade(T0 + 3700, TK, 0.40, 1, "yes")]                       # exit offer at 40c lifted
    q = quote(T0 + 1, {TK: 0.45})
    q["markets"][0]["shard"] = 2
    q["eligible_by_shard"] = {"2": 2}
    st, log = run(tmp_path, msgs, [q, place(T0 + 1, "a", TK, "yes", 0.15)])
    fills = [kw for k, kw in log if k == "entry_fill"]
    assert fills and all(f["shard"] == 2 for f in fills)
    assert len(st["trips"]) == 1 and st["trips"][0]["shard"] == 2
    sm = H.summarize(st, T0 + 7200)
    assert sm["by_shard"] == {"2": {"fills": len(fills), "trips": 1}}
    assert list(sm["per_day"].values())[0]["eligible_by_shard_max"] == {"2": 2}
    H.write_md(sm, str(tmp_path / "s.md"))
    assert "By shard" in open(tmp_path / "s.md").read()


def test_old_state_without_shards_still_summarizes(tmp_path):
    """Quotes logged before 2026-12-30 carry no shard: fills fall back to the market record, summaries still build."""
    msgs = [snap(T0, TK, [(0.15, 0)], [(0.55, 5)]), trade(T0 + 10, TK, 0.10, 5, "no")]
    st, log = run(tmp_path, msgs, [quote(T0 + 1, {TK: 0.45}), place(T0 + 1, "a", TK, "yes", 0.15)])
    assert [kw["shard"] for k, kw in log if k == "entry_fill"] == [None]
    sm = H.summarize(st, T0 + 7200)
    assert sm["by_shard"] == {"None": {"fills": 1, "trips": 0}}
    assert list(sm["per_day"].values())[0]["eligible_by_shard_max"] == {}


def test_event_line_accepts_rows_with_their_own_t():
    line = H.event_line("entry_fill", 1767225600.0, dict(t=1767225600.0, ts="x", ticker="T", n=1.0))
    d = json.loads(line)
    assert d["kind"] == "entry_fill" and d["ticker"] == "T" and d["ts"] == "x"
    assert json.loads(H.event_line("cancel", 5.0, dict(id=1)))["t"] == 5.0
