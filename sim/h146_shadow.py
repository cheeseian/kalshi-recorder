"""H146 paper shadow (monitoring tool, not a trial; spec: kalshi-edge strategies/H146_dump_catcher/shadow/spec.md).

Replays every H146 decision the DRY pilot runner logged (pilot-data:events/*.jsonl) against the recorder's websocket L2
book (cryptolong-l2-YYYYMM release assets) with queue-aware fills: a post-only bid joins the back of the displayed queue,
only trades at its price reduce the size ahead, a trade through its price fills it up to the print size. The shadow keeps
the pilot's state the dry runner cannot (fills, the one-fill-per-market-per-24 h and one-position-per-event blocks, the
$5 cap, the exit rule, the paper kill rules). Never places orders; public endpoints only (no Kalshi key).

Incremental: state (orders, positions, ledger, processed assets) lives in <out>/state.json; each asset is processed once,
in time order, and only after the pilot log has an h146_quote at or after the asset's last message. Each asset begins
with fresh orderbook snapshots, so books are not persisted.

  python3 sim/h146_shadow.py --events <pilot-data>/events --l2 <dir of cryptolong_l2_*.jsonl.gz> --out <dir> [--fetch]
"""
import argparse
import datetime as dt
import glob
import gzip
import heapq
import json
import math
import os
import random
import re
import subprocess
import sys
import zlib

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pub_api  # noqa: E402

REPO = "cheeseian/kalshi-recorder"
TAG_PREFIX = "cryptolong-l2-"
START_T = 1798047343.0            # first dry H146 decision, 2026-12-23T17:35:43Z
LAT, SIB_CANCEL, CAP_LAG = 0.4, 1.0, 5.0
CAP, EXIT_DISC, EXIT_MIN, EXIT_AFTER = 5.00, 0.05, 0.03, 86400
KILL_LOSS, KILL_EVENT, KILL_MEAN, KILL_MEAN_AFTER = -2.50, -1.50, -0.05, 15
CHECK_EVERY = 60.0
EPS = 1e-9
RX = re.compile(r'\{"rx":\s*(\d+)')


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")


def maker_fee(p, n):
    return math.ceil(0.0175 * p * (1 - p) * n * 10000 - 1e-9) / 10000


def taker_fee(p, n):
    return math.ceil(0.07 * p * (1 - p) * n * 100 - 1e-9) / 100


def key(p):
    return int(round(float(p) * 10000))


def other(s):
    return "no" if s == "yes" else "yes"


def exit_target(side_fair, entry):
    return min(0.99, math.ceil(max(side_fair - EXIT_DISC, entry + EXIT_MIN) * 100 - 1e-9) / 100)


# ---------------------------------------------------------------- state
def new_state():
    return {"version": 1, "assets": [], "t_done": 0.0, "dry_seen": 0, "orders": {}, "positions": {}, "dry_resting": {},
            "last_fill": {}, "fairs": {}, "pending": [], "trips": [], "fills": [], "kill": None, "markets": {},
            "coverage": [], "quotes": {}, "skipped": {}, "pt": {"at_price_prints": 0, "at_price_cleared": 0,
                                                              "through_prints": 0}, "seq": 0, "max_at_risk": {}}


class Shadow:
    def __init__(self, st, log):
        self.s, self.log = st, log          # log(kind, **row): appended to events.jsonl
        self.books, self.valid = {}, set()
        self.now = 0.0
        self.last_check = 0.0

    # ----- helpers
    def at_risk(self):
        s = self.s
        bids = sum(o["price"] * o["rem"] for o in s["orders"].values() if o["kind"] == "entry")
        pos = sum(p["cost"] / p["n_in"] * p["n"] for p in s["positions"].values() if p["n"] > EPS)
        return bids + pos

    def note_risk(self):
        d = day(self.now)
        self.s["max_at_risk"][d] = round(max(self.s["max_at_risk"].get(d, 0.0), self.at_risk()), 4)

    def skip(self, reason):
        d = self.s["skipped"].setdefault(day(self.now), {})
        d[reason] = d.get(reason, 0) + 1

    def market(self, tk):
        m = self.s["markets"].get(tk)
        wall = dt.datetime.now(dt.timezone.utc).timestamp()
        stale = m is None or "close_ts" not in m or (m["close_ts"] < wall and m.get("result") in (None, "")
                                                       and wall - m.get("fetched", 0) > 3600)
        if stale:
            got = fetch_market(tk)
            if got:
                got["fetched"] = wall
                m = {**(m or {}), **got}
            m = m or {}
            self.s["markets"][tk] = m
        return m

    def event_of(self, tk):
        return self.market(tk).get("event") or tk.rsplit("-", 1)[0]

    def blocked(self, tk, ev):
        lf = self.s["last_fill"].get(tk)
        if lf is not None and self.now - lf < 86400:
            return "fill in last 24 h"
        if any(p["event"] == ev and p["n"] > EPS for p in self.s["positions"].values()):
            return "open position in event"
        return None

    def push(self, t, kind, **kw):
        self.s["seq"] += 1
        heapq.heappush(self.s["pending"], [t, self.s["seq"], kind, kw])

    # ----- order primitives: every resting order is a bid on side b at price p
    def join(self, o):
        bk = self.books.get(o["ticker"])
        if o["ticker"] in self.valid and bk is not None:
            o["ahead"] = bk[o["b"]].get(key(o["bp"]), 0.0)
            o["joined"] = True
            o.setdefault("ahead0", o["ahead"])
        else:
            o["joined"] = False

    def crosses(self, o):
        bk = self.books.get(o["ticker"])
        if o["ticker"] not in self.valid or bk is None or not bk[other(o["b"])]:
            return False
        best_other = max(bk[other(o["b"])]) / 10000
        return o["bp"] >= 1 - best_other - EPS

    def add_order(self, oid, kind, tk, ev, b, bp, size, meta):
        o = dict(id=oid, kind=kind, ticker=tk, event=ev, b=b, bp=round(bp, 4), size=size, rem=size, placed=self.now,
                 cap_due=None, **meta)
        o["price"] = o["bp"] if kind == "entry" else round(1 - o["bp"], 4)
        self.join(o)
        self.s["orders"][oid] = o
        return o

    def cancel(self, oid, reason):
        o = self.s["orders"].pop(oid, None)
        if o is not None:
            self.log("cancel", id=oid, ticker=o["ticker"], order_kind=o["kind"], reason=reason, rem=o["rem"])

    # ----- dry decisions
    def dry_place(self, e):
        oid = e["order_id"]
        info = dict(ticker=e["ticker"], event=e.get("event"), side=e["side"], price=float(e["price"]),
                    size=float(e["count"]), dry_t=e["t"])
        self.s["dry_resting"][oid] = info
        self.push(e["t"] + LAT, "place", oid=oid)

    def try_place(self, oid, info, why="dry place"):
        s = self.s
        if oid in s["orders"]:
            return
        if s["kill"]:
            self.skip("paper kill"); return
        ev = info.get("event") or self.event_of(info["ticker"])
        r = self.blocked(info["ticker"], ev)
        if r:
            self.skip(r); return
        if self.at_risk() + info["price"] * info["size"] > CAP + EPS:
            self.skip("cap $5"); return
        o = self.add_order(oid, "entry", info["ticker"], ev, info["side"], info["price"], info["size"], {})
        if self.crosses(o):
            s["orders"].pop(oid)
            self.skip("would cross (post-only)"); return
        self.log("place", id=oid, ticker=o["ticker"], side=o["b"], price=o["price"], size=o["size"], why=why,
                 ahead=o.get("ahead") if o["joined"] else None, joined=o["joined"])
        self.note_risk()

    def dry_cancel(self, e):
        oid = e["order_id"]
        self.s["dry_resting"].pop(oid, None)
        self.push(e["t"] + LAT, "cancel", oid=oid, reason="dry cancel: " + str(e.get("reason"))[:80])

    def quote(self, e):
        s = self.s
        h = e.get("hour") or iso(e["t"])
        s["quotes"][h] = dict(t=e["t"], n_universe=e.get("n_universe"), n_eligible=e.get("n_eligible"),
                              eligible_by_shard=e.get("eligible_by_shard"),
                              n_candidates=e.get("n_candidates"), placed=e.get("placed"), kept=e.get("kept"),
                              min_days=min([r.get("days", 1e9) for r in e.get("markets") or []] or [None]) if e.get("markets") else None)
        for r in e.get("markets") or []:
            if r.get("fair") is not None:
                s["fairs"][r["ticker"]] = r["fair"]
            if r.get("event"):
                s["markets"].setdefault(r["ticker"], {}).setdefault("event", r["event"])
            if r.get("shard") is not None:
                s.setdefault("shards", {})[r["ticker"]] = r["shard"]
        self.push(e["t"] + LAT, "requote")

    def requote(self):
        s = self.s
        for oid, o in list(s["orders"].items()):       # partial-fill remainders and blocked bids
            if o["kind"] == "entry":
                r = self.blocked(o["ticker"], o["event"])
                if r or s["kill"]:
                    self.cancel(oid, r or "paper kill")
        for oid, info in sorted(s["dry_resting"].items(), key=lambda kv: kv[1]["dry_t"]):
            if oid not in s["orders"]:
                self.try_place(oid, info, why="adopted at requote")
        for tk in list(s["positions"]):
            self.manage_exit(tk)

    def shard(self, tk):
        """Exchange shard of a ticker: from the dry quote rows, else the public market record (None if unknown)."""
        sh = self.s.get("shards", {}).get(tk)
        return sh if sh is not None else (self.market(tk) or {}).get("shard")

    # ----- fills
    def fill(self, o, n, px):
        s = self.s
        n = round(min(n, o["rem"]), 4)
        if n <= EPS:
            return
        o["rem"] = round(o["rem"] - n, 4)
        fee = maker_fee(o["price"], n)
        tk = o["ticker"]
        if o["kind"] == "entry":
            p = s["positions"].get(tk)
            if p is None or p["n"] <= EPS:
                m = self.market(tk)
                p = dict(ticker=tk, event=o["event"], side=o["b"], n=0.0, n_in=0.0, cost=0.0, fees=0.0, since=self.now,
                         proceeds=0.0, exit_fees=0.0, exits=[], entries=[], shard=self.shard(tk), ttc_days=round((m.get("close_ts", 0) - self.now) / 86400, 2))
                s["positions"][tk] = p
            p["n"] = round(p["n"] + n, 4); p["n_in"] = round(p["n_in"] + n, 4)
            p["cost"] += o["price"] * n; p["fees"] += fee
            p["entries"].append(dict(t=self.now, price=o["price"], n=n, fee=fee, ahead0=o.get("ahead0"), order=o["id"]))
            s["last_fill"][tk] = self.now
            row = dict(t=self.now, ts=iso(self.now), ticker=tk, event=o["event"], side=o["b"], price=o["price"], n=n,
                       fee=fee, ahead0=o.get("ahead0"), shard=p.get("shard"), ttc_days=p["ttc_days"], fair=s["fairs"].get(tk), order=o["id"])
            s["fills"].append(row)
            self.log("entry_fill", **row)
            for oid2, o2 in list(s["orders"].items()):
                if o2["kind"] == "entry" and oid2 != o["id"] and (o2["ticker"] == tk or o2["event"] == o["event"]):
                    self.push(self.now + SIB_CANCEL, "cancel", oid=oid2, reason="sibling of an entry fill")
            self.manage_exit(tk, force=True)
        else:
            p = s["positions"][tk]
            self.close_part(p, n, o["price"], fee, "offer")
        if o["rem"] <= EPS:
            s["orders"].pop(o["id"], None)
        self.note_risk()

    def close_part(self, p, n, px, fee, how):
        n = round(min(n, p["n"]), 4)
        p["n"] = round(p["n"] - n, 4); p["proceeds"] += px * n; p["exit_fees"] += fee
        p["exits"].append(dict(t=self.now, price=px, n=n, fee=fee, how=how))
        self.log("exit_fill", ticker=p["ticker"], price=px, n=n, fee=fee, how=how)
        if p["n"] <= 0.005:
            self.finish(p)

    def finish(self, p):
        s = self.s
        for oid, o in list(s["orders"].items()):
            if o["kind"] == "exit" and o["ticker"] == p["ticker"]:
                s["orders"].pop(oid)
        pnl = p["proceeds"] - p["exit_fees"] - p["cost"] - p["fees"]
        trip = dict(ticker=p["ticker"], event=p["event"], side=p["side"], entry_t=p["since"], entry_ts=iso(p["since"]),
                    exit_ts=iso(self.now), n=round(p["n_in"], 4), entry=round(p["cost"] / p["n_in"], 4),
                    exit=round(p["proceeds"] / p["n_in"], 4), fees=round(p["fees"] + p["exit_fees"], 4),
                    pnl=round(pnl, 4), c_per_ct=round(100 * pnl / p["n_in"], 2), ttc_days=p["ttc_days"], shard=p.get("shard"),
                    exit_how=",".join(sorted({x["how"] for x in p["exits"]})))
        s["trips"].append(trip)
        s["positions"].pop(p["ticker"], None)
        self.log("trip", **trip)
        self.check_kill()

    def check_kill(self):
        s = self.s
        if s["kill"]:
            return
        tr = s["trips"]
        real = sum(t["pnl"] for t in tr)
        by_ev = {}
        for t in tr:
            by_ev[t["event"]] = by_ev.get(t["event"], 0.0) + t["pnl"]
        worst = min(by_ev.items(), key=lambda kv: kv[1], default=(None, 0.0))
        n_ct = sum(t["n"] for t in tr)
        reason = None
        if real <= KILL_LOSS + EPS:
            reason = f"realized {real:.2f} <= {KILL_LOSS:.2f}"
        elif worst[1] < KILL_EVENT - EPS:
            reason = f"event {worst[0]} {worst[1]:.2f} < {KILL_EVENT:.2f}"
        elif len(s["fills"]) >= KILL_MEAN_AFTER and n_ct > 0 and real / n_ct < KILL_MEAN - EPS:
            reason = f"mean {100 * real / n_ct:.2f}c/ct < -5c after {len(s['fills'])} fills"
        if reason:
            s["kill"] = dict(t=self.now, ts=iso(self.now), reason=reason)
            self.log("paper_kill", reason=reason)
            for oid, o in list(s["orders"].items()):
                if o["kind"] == "entry":
                    self.cancel(oid, "paper kill")

    # ----- exits
    def side_bids(self, tk, side):
        bk = self.books.get(tk)
        if tk not in self.valid or bk is None:
            return None
        return sorted(((k / 10000, q) for k, q in bk[side].items() if q > EPS), reverse=True)

    def sell_into_bids(self, p, floor, how):
        lv = self.side_bids(p["ticker"], p["side"])
        if lv is None:
            return False
        left, done = p["n"], False
        for px, q in lv:
            if px < floor - EPS or left <= EPS:
                break
            n = round(min(left, q), 4)
            self.close_part(p, n, px, taker_fee(px, n), how)
            left = round(left - n, 4); done = True
            if p["ticker"] not in self.s["positions"]:
                break
        return done

    def manage_exit(self, tk, force=False):
        s = self.s
        p = s["positions"].get(tk)
        if p is None or p["n"] <= EPS:
            return
        if self.now - p["since"] >= EXIT_AFTER:
            return                                       # handled by the 24 h clock
        entry = p["cost"] / p["n_in"]
        fv = s["fairs"].get(tk)
        sf = None if fv is None else (fv if p["side"] == "yes" else 1 - fv)
        target = exit_target(sf if sf is not None else 0.0, entry)
        ex = [o for o in s["orders"].values() if o["kind"] == "exit" and o["ticker"] == tk]
        if not force and any(abs(o["price"] - target) < EPS and abs(o["rem"] - p["n"]) < 0.011 for o in ex):
            return
        for o in ex:
            self.cancel(o["id"], f"re-price exit to {target:.2f}")
        lv = self.side_bids(tk, p["side"])
        if lv and lv[0][0] >= target - EPS:
            self.sell_into_bids(p, target, "bid >= target")
            if tk not in s["positions"]:
                return
        s["seq"] += 1
        self.add_order(f"x{s['seq']}", "exit", tk, p["event"], other(p["side"]), 1 - target, p["n"], {})

    def clock(self):
        s = self.s
        for tk, p in list(s["positions"].items()):
            m = self.market(tk)
            if m.get("close_ts") and self.now >= m["close_ts"]:
                continue                                 # settles; see settle()
            if self.now - p["since"] >= EXIT_AFTER:
                for o in [o for o in s["orders"].values() if o["kind"] == "exit" and o["ticker"] == tk]:
                    self.cancel(o["id"], "24 h exit at the bid")
                self.sell_into_bids(p, 0.01, "24 h at bid")

    # ----- L2
    def on_msg(self, d, t):
        ty = d.get("type")
        if ty == "seq_gap":
            self.valid.clear(); return
        m = d.get("msg") or {}
        tk = m.get("market_ticker")
        if not tk:
            return
        if ty == "orderbook_snapshot":
            self.books[tk] = {"yes": {key(p): float(q) for p, q in m.get("yes_dollars_fp", [])},
                              "no": {key(p): float(q) for p, q in m.get("no_dollars_fp", [])}}
            self.valid.add(tk)
            for o in self.s["orders"].values():          # gap end / first coverage: keep place only if still shown
                if o["ticker"] == tk:
                    shown = self.books[tk][o["b"]].get(key(o["bp"]), 0.0)
                    if not o["joined"]:
                        o["ahead"] = shown; o["joined"] = True; o.setdefault("ahead0", shown)
                    elif shown < o["ahead"] - EPS:
                        o["ahead"] = shown
            return
        if tk not in self.valid:
            return
        bk = self.books[tk]
        if ty == "orderbook_delta":
            sd, k = m["side"], key(m["price_dollars"])
            q = bk[sd].get(k, 0.0) + float(m["delta_fp"])
            if q > EPS:
                bk[sd][k] = q
            else:
                bk[sd].pop(k, None)
            for o in self.s["orders"].values():
                if o["ticker"] == tk and o["b"] == sd and key(o["bp"]) == k and o["cap_due"] is None:
                    o["cap_due"] = t + CAP_LAG
        elif ty == "trade":
            yp, n, taker = float(m["yes_price_dollars"]), float(m["count_fp"]), m["taker_side"]
            for o in list(self.s["orders"].values()):
                if o["ticker"] != tk or not o["joined"] or o["id"] not in self.s["orders"]:
                    continue
                self.apply_cap(o, t)
                if taker == o["b"]:
                    continue
                bpx = yp if o["b"] == "yes" else 1 - yp
                if bpx < o["bp"] - EPS:
                    if o["kind"] == "entry":
                        self.s["pt"]["through_prints"] += 1
                    self.fill(o, n, o["price"])
                elif abs(bpx - o["bp"]) < 5e-5:
                    o["ahead"] -= n
                    if o["kind"] == "entry":
                        self.s["pt"]["at_price_prints"] += 1
                    if o["ahead"] < -EPS:
                        if o["kind"] == "entry":
                            self.s["pt"]["at_price_cleared"] += 1
                        self.fill(o, -o["ahead"], o["price"])
                        o["ahead"] = 0.0

    def apply_cap(self, o, t):
        if o["cap_due"] is not None and t >= o["cap_due"]:
            shown = self.books.get(o["ticker"], {}).get(o["b"], {}).get(key(o["bp"]), 0.0)
            o["ahead"] = min(o["ahead"], shown); o["cap_due"] = None

    def advance(self, t):
        """Run pending actions due by t, then the 24 h clock."""
        s = self.s
        while s["pending"] and s["pending"][0][0] <= t:
            pt, _, kind, kw = heapq.heappop(s["pending"])
            self.now = max(self.now, pt)
            if kind == "place":
                info = s["dry_resting"].get(kw["oid"])
                if info:
                    self.try_place(kw["oid"], info)
            elif kind == "cancel":
                self.cancel(kw["oid"], kw["reason"])
            elif kind == "requote":
                self.requote()
        self.now = max(self.now, t)
        if t - self.last_check >= CHECK_EVERY:
            self.last_check = t
            for o in s["orders"].values():
                self.apply_cap(o, t)
            self.clock()

    # ----- settlement and marks
    def settle(self):
        s = self.s
        for tk, p in list(s["positions"].items()):
            m = self.market(tk)
            if m.get("result") in ("yes", "no") or m.get("settlement_value") is not None and m.get("status") in ("settled", "finalized", "determined"):
                v = yes_value(m)
                self.now = max(self.now, m.get("close_ts") or self.now)
                sv = v if p["side"] == "yes" else 1 - v
                self.close_part(p, p["n"], sv, 0.0, "settlement")
        for f in s["fills"]:
            if f.get("settle_c") is None:
                m = self.market(f["ticker"])
                if m.get("result") in ("yes", "no"):
                    v = yes_value(m)
                    sv = v if f["side"] == "yes" else 1 - v
                    f["settle_c"] = round(100 * (sv - f["price"] - f["fee"] / f["n"]), 2)
                    self.log("fill_settled", ticker=f["ticker"], order=f["order"], settle_c=f["settle_c"])


def yes_value(m):
    if m.get("result") == "yes":
        return 1.0
    if m.get("result") == "no":
        return 0.0
    return float(m.get("settlement_value") or 0) / (100 if float(m.get("settlement_value") or 0) > 1.5 else 1)


def fetch_market(tk):
    try:
        m = pub_api.get(f"/markets/{tk}")["market"]
    except Exception as e:  # noqa: BLE001
        print("market fetch failed", tk, repr(e)[:200], flush=True)
        return None
    ct = dt.datetime.fromisoformat(m["close_time"].replace("Z", "+00:00")).timestamp()
    sv = m.get("settlement_value_dollars") or m.get("settlement_value")
    return dict(event=m.get("event_ticker"), close_ts=ct, status=m.get("status"), result=m.get("result") or None,
                settlement_value=sv, shard=m.get("exchange_index"))


# ---------------------------------------------------------------- inputs
def load_dry(events_dir):
    out = []
    for fn in sorted(glob.glob(os.path.join(events_dir, "*.jsonl"))):
        for line in open(fn):
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("pilot") != "h146" or e.get("mode") != "dry":
                continue
            if e["kind"] == "h146_quote" or (e["kind"] in ("place", "cancel") and e.get("order_kind") == "entry"):
                out.append(e)
    out.sort(key=lambda e: e["t"])
    return out


def asset_stamp(name):
    return name.split("_")[2]                           # cryptolong_l2_YYYYMMDDTHHMM_runid.jsonl.gz


def fetch_assets(l2_dir, done):
    os.makedirs(l2_dir, exist_ok=True)
    rel = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/releases?per_page=100"], check=True,
                                    capture_output=True, text=True).stdout)
    got = []
    for r in rel:
        if not r["tag_name"].startswith(TAG_PREFIX):
            continue
        for a in r["assets"]:
            if a["name"] in done or asset_stamp(a["name"]) < "20261223T1700":
                continue
            fn = os.path.join(l2_dir, a["name"])
            if not os.path.exists(fn) or os.path.getsize(fn) != a["size"]:
                with open(fn + ".part", "wb") as f:
                    subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                                    f"repos/{REPO}/releases/assets/{a['id']}"], check=True, stdout=f)
                os.replace(fn + ".part", fn)
            got.append(a["name"])
    return got


def last_rx(fn):
    t0 = t1 = None
    with gzip.open(fn, "rt") as f:
        for line in f:
            mt = RX.match(line)
            if mt:
                t = int(mt.group(1)) / 1e9
                t0 = t if t0 is None else t0
                t1 = t
    return t0, t1


def run_asset(sh, fn, dry, rows):
    s = sh.s
    t0, t1 = rows
    i = s["dry_seen"]
    seg_start, prev = None, None
    sh.books, sh.valid = {}, set()
    with gzip.open(fn, "rt") as f:
        for line in f:
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            t = e["rx"] / 1e9
            while i < len(dry) and dry[i]["t"] <= t:
                sh.advance(dry[i]["t"])
                ev = dry[i]
                sh.now = max(sh.now, ev["t"])
                {"place": sh.dry_place, "cancel": sh.dry_cancel, "h146_quote": sh.quote}[ev["kind"]](ev)
                i += 1
            sh.advance(t)
            d = e["m"]
            if d.get("type") == "seq_gap":
                if seg_start is not None and prev is not None:
                    s["coverage"].append([seg_start, prev])
                seg_start = None
            elif seg_start is None and d.get("type") == "orderbook_snapshot":
                seg_start = t
            sh.on_msg(d, t)
            prev = t
    if seg_start is not None and prev is not None:
        s["coverage"].append([seg_start, prev])
    while i < len(dry) and dry[i]["t"] <= t1:
        ev = dry[i]; sh.advance(ev["t"]); sh.now = max(sh.now, ev["t"])
        {"place": sh.dry_place, "cancel": sh.dry_cancel, "h146_quote": sh.quote}[ev["kind"]](ev)
        i += 1
    sh.advance(t1)
    sh.books, sh.valid = {}, set()                      # nothing fills between assets
    s["dry_seen"], s["t_done"] = i, t1


# ---------------------------------------------------------------- report
def boot_ci(trips, n_boot=5000, seed=146):
    if not trips:
        return None, None, None
    ev = {}
    for t in trips:
        ev.setdefault(t["event"], []).append(t)
    keys = sorted(ev)
    mean = 100 * sum(t["pnl"] for t in trips) / sum(t["n"] for t in trips)
    if len(keys) < 2:
        return mean, None, None
    rng = random.Random(seed)
    ms = []
    for _ in range(n_boot):
        pn = ct = 0.0
        for _k in range(len(keys)):
            for t in ev[keys[rng.randrange(len(keys))]]:
                pn += t["pnl"]; ct += t["n"]
        ms.append(100 * pn / ct)
    ms.sort()
    return mean, ms[int(0.05 * n_boot)], ms[int(0.95 * n_boot) - 1]


def coverage_by_day(cov):
    out = {}
    for a, b in cov:
        t = a
        while t < b:
            d = day(t)
            end = min(b, dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() + 86400)
            out[d] = out.get(d, 0.0) + (end - t)
            t = end
    return {d: round(v / 86400, 3) for d, v in out.items()}


def summarize(s, now):
    tr = s["trips"]
    mean, lo, hi = boot_ci(tr)
    real = sum(t["pnl"] for t in tr)
    marks = {}
    for tk, p in s["positions"].items():
        marks[tk] = dict(side=p["side"], n=p["n"], entry=round(p["cost"] / p["n_in"], 4), since=iso(p["since"]))
    days = sorted({day(q["t"]) for q in s["quotes"].values()})
    per_day = {}
    for d in days:
        qs = [q for q in s["quotes"].values() if day(q["t"]) == d]
        per_day[d] = dict(quotes=len(qs), eligible_min=min((q["n_eligible"] or 0) for q in qs),
                          eligible_max=max((q["n_eligible"] or 0) for q in qs),
                          universe=max((q["n_universe"] or 0) for q in qs),
                          eligible_by_shard_max=shard_max(qs),
                          fills=sum(1 for f in s["fills"] if day(f["t"]) == d),
                          trips_closed=sum(1 for t in tr if t["exit_ts"][:10] == d),
                          max_at_risk=s["max_at_risk"].get(d), skipped=s["skipped"].get(d, {}),
                          coverage=coverage_by_day(s["coverage"]).get(d))
    sett = [f["settle_c"] for f in s["fills"] if f.get("settle_c") is not None]
    return dict(updated=iso(now), processed_through=iso(s["t_done"]) if s["t_done"] else None, assets=len(s["assets"]),
                fills=len(s["fills"]), contracts=round(sum(f["n"] for f in s["fills"]), 4), trips=len(tr),
                realized=round(real, 4), c_per_ct=None if mean is None else round(mean, 2),
                ci90=None if lo is None else [round(lo, 2), round(hi, 2)], events=len({t["event"] for t in tr}),
                hold_to_settlement_c=None if not sett else round(sum(sett) / len(sett), 2), n_settled_fills=len(sett),
                open_positions=marks, resting=len([o for o in s["orders"].values() if o["kind"] == "entry"]),
                kill=s["kill"], queue=s["pt"], per_day=per_day, by_shard=by_shard_counts(s), bar="H146-prosp: >= 40 fills with completed exit; "
                "mean > 0 with event-clustered 90% CI > 0 (read descriptively, spec shadow/spec.md)")


def shard_max(qs):
    """Per-shard max of the dry runner's eligible count over a day's quotes (quotes before 2026-12-30 have no split)."""
    out = {}
    for q in qs:
        for k, v in (q.get("eligible_by_shard") or {}).items():
            out[str(k)] = max(out.get(str(k), 0), v or 0)
    return out


def by_shard_counts(s):
    """Entry fills and closed round trips per exchange shard (shadow/spec.md amendment 2026-12-30). Counts only."""
    out = {}
    for f in s["fills"]:
        r = out.setdefault(str(f.get("shard")), dict(fills=0, trips=0))
        r["fills"] += 1
    for t in s["trips"]:
        r = out.setdefault(str(t.get("shard")), dict(fills=0, trips=0))
        r["trips"] += 1
    return out


def write_md(sm, path):
    L = [f"# H146 paper shadow (monitoring, not a trial)\n", f"Updated {sm['updated']}; L2 processed through "
         f"{sm['processed_through']} ({sm['assets']} assets).\n",
         f"- Entry fills: **{sm['fills']}** ({sm['contracts']} contracts); closed round trips {sm['trips']} over "
         f"{sm['events']} events; realized ${sm['realized']:+.4f}; mean {sm['c_per_ct']} c/ct, 90% CI {sm['ci90']}",
         f"- Hold-to-settlement markout {sm['hold_to_settlement_c']} c/ct over {sm['n_settled_fills']} settled fills",
         f"- Open positions {len(sm['open_positions'])}: {sm['open_positions']}",
         f"- Resting shadow entry bids {sm['resting']}; paper kill {sm['kill']}",
         f"- By shard (fills / closed trips): {sm.get('by_shard')}",
         f"- Queue: {sm['queue']}", f"- Bar: {sm['bar']}\n", "| day (UTC) | quotes | eligible (min-max) | eligible by shard (max) | "
         "fills | trips closed | max at risk | L2 coverage | not placed |", "|---|---|---|---|---|---|---|---|---|"]
    for d, r in sm["per_day"].items():
        L.append(f"| {d} | {r['quotes']} | {r['eligible_min']}-{r['eligible_max']} | {r.get('eligible_by_shard_max') or ''} | {r['fills']} | {r['trips_closed']} | "
                 f"{r['max_at_risk']} | {r['coverage']} | {r['skipped']} |")
    open(path, "w").write("\n".join(L) + "\n")



def event_line(kind, now, kw):
    """One events.jsonl line. kw may carry its own t/ts (entry_fill rows do); those win over the shadow clock.
    Before 2027-01-02 this built dict(kind=, t=, ts=, **kw) and crashed on the first paper fill ever."""
    row = dict(kind=kind, t=round(now, 3), ts=iso(now))
    row.update(kw)
    return json.dumps(row, separators=(",", ":")) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", required=True)
    ap.add_argument("--l2", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fetch", action="store_true", help="download new cryptolong-l2 assets with gh api")
    ap.add_argument("--delete", action="store_true", help="delete each asset after processing (CI)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    sp = os.path.join(a.out, "state.json")
    st = json.load(open(sp)) if os.path.exists(sp) else new_state()
    evf = open(os.path.join(a.out, "events.jsonl"), "a")

    def log(kind, **kw):
        evf.write(event_line(kind, sh.now, kw))

    sh = Shadow(st, log)
    dry = [e for e in load_dry(a.events) if e["t"] >= START_T - 1]
    if a.fetch:
        fetch_assets(a.l2, set(st["assets"]))
    last_quote = max((e["t"] for e in dry if e["kind"] == "h146_quote"), default=0)
    files = sorted((f for f in glob.glob(os.path.join(a.l2, "cryptolong_l2_*.jsonl.gz"))
                    if os.path.basename(f) not in st["assets"]), key=lambda f: asset_stamp(os.path.basename(f)))
    for fn in files:
        t0, t1 = last_rx(fn)
        if t1 is None or t1 < START_T:
            st["assets"].append(os.path.basename(fn)); continue
        if t0 < st["t_done"] - 1:
            print("asset overlaps processed data, skipped:", fn, flush=True)
            st["assets"].append(os.path.basename(fn)); continue
        if t1 > last_quote:
            print("pilot log not yet past", iso(t1), "- waiting:", os.path.basename(fn), flush=True)
            break
        print("processing", os.path.basename(fn), iso(t0), "->", iso(t1), flush=True)
        run_asset(sh, fn, dry, (t0, t1))
        st["assets"].append(os.path.basename(fn))
        if a.delete:
            os.remove(fn)
    sh.now = max(sh.now, st["t_done"])
    sh.settle()
    evf.close()
    sm = summarize(st, dt.datetime.now(dt.timezone.utc).timestamp())
    with open(os.path.join(a.out, "runs.jsonl"), "a") as f:
        f.write(json.dumps({k: v for k, v in sm.items() if k != "per_day"}, separators=(",", ":")) + "\n")
    json.dump(sm, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    write_md(sm, os.path.join(a.out, "latest.md"))
    json.dump(st, open(sp + ".tmp", "w"), separators=(",", ":"))
    os.replace(sp + ".tmp", sp)
    print(open(os.path.join(a.out, "latest.md")).read())


if __name__ == "__main__":
    main()
