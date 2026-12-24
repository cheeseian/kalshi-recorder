"""H162 standing mispricing scanner (spec: kalshi-edge strategies/H162_ladder_mispricing_scanner/spec.md). Research only,
never orders; public endpoints only (GET /markets for strikes and results).

Model-free no-arbitrage checks on every KXBTCD/KXETHD threshold and KXBTC/KXETH range market of an event key (asset,
close hour): mono (YES Ka + NO Kb, Kb within 10 strikes), rsum (YES on every range market, NO on every range market),
rvt (exact partitions: left half-line NO(D K1)|YES(less), 0-10 tiling buckets, right half-line YES(D K2)|YES(greater);
each partition bought as is (pays 1) and opposite (pays m)). Gap = cost at the top asks + 0.07p(1-p) per contract <
payoff. Every episode is logged (gap census); each gets one sequential IOC attempt per config (L x C), legs at t + jL
limited to the detection ask, whole contracts <= 10, cent-rounded taker fee per order, short legs' excess unwound into
the bids at the next step, capital locked to the close. With --control, the attempts' baskets are re-executed at the
pre-drawn random times instead (random-timing control).

Usage: python sim/l2_h162.py --out PREFIX [--meta meta.json] [--control control.csv] FILE.jsonl.gz [FILE2 ...]
Files of one recording are merged by receive time. Outputs PREFIX_episodes.csv, PREFIX_attempts.csv (or
PREFIX_control.csv), PREFIX_keys.csv, PREFIX_span.json, PREFIX_snap.csv (60 s KXBTCD/KXETHD tops, for descriptive class b)."""
import os, sys, gzip, json, math, time, heapq, argparse, urllib.request, datetime as dt
import numpy as np
try:
    import orjson
    loads = orjson.loads
except ImportError:                                   # pragma: no cover
    loads = json.loads

SERIES = {b"KXBTCD-": ("BTC", "d"), b"KXETHD-": ("ETH", "d"), b"KXBTC-": ("BTC", "r"), b"KXETH-": ("ETH", "r")}
EVAL_MS, COOL_MS, NMAX, MAXMID, MONO_W = 100, 5000, 10, 10, 10
LATS, CAPS = (250, 500), (40.0, 100.0)
MISSING = 50.0                                         # cost of a leg with no ask: blocks every basket
API = "https://api.elections.kalshi.com/trade-api/v2"


def raw_fee(p, q): return 0.07 * p * (1 - p) * q
def fee_c(raw): return math.ceil(raw * 100 - 1e-9) / 100           # taker fee rounded up to the cent per order
def leg_cost(a): return a + raw_fee(a, 1)


def get_json(url, tries=12):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-scanner"}), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(min(60, 2 ** i))                    # 429s when several scanners share an IP


class Meta:
    """Event metadata (strikes, results, close) from public GET /markets, cached in a JSON file."""
    def __init__(self, path):
        self.path = path; self.d = json.load(open(path)) if path and os.path.exists(path) else {}; self.dirty = False

    def event(self, ev):
        if ev not in self.d or any(not m.get("result") for m in self.d[ev]):
            try:
                ms, cur = [], ""
                while True:
                    j = get_json(f"{API}/markets?event_ticker={ev}&limit=1000" + (f"&cursor={cur}" if cur else ""))
                    ms += j.get("markets", []); cur = j.get("cursor") or ""
                    if not cur: break
                self.d[ev] = [dict(ticker=m["ticker"], st=m.get("strike_type"), fl=m.get("floor_strike"), cap=m.get("cap_strike"),
                                   result=m.get("result") or "", close=m.get("close_time"), ev_val=m.get("expiration_value")) for m in ms]
                self.dirty = True; time.sleep(0.25)
            except Exception as e:                   # never build an event key from partial metadata
                if ev in self.d and self.d[ev]: print("meta refresh failed, using cache", ev, e, flush=True)
                else: raise
        return self.d[ev]

    def save(self):
        if self.path and self.dirty: json.dump(self.d, open(self.path, "w"))


def cents(x): return int(round(float(x) * 100))


class Key:
    """One (asset, close-hour suffix): positions, cost vector, basket matrix."""
    def __init__(self, name, mk):
        self.name = name; self.pos = {}; self.plist = []; self.tick = {}; self.result = {}; self.close_ms = None
        dig, buck, less, great = [], [], [], []
        for m in mk:
            t = m["ticker"]; st = m["st"]; self.result[t] = m["result"]
            if m.get("close"): self.close_ms = int(dt.datetime.fromisoformat(m["close"].replace("Z", "+00:00")).timestamp() * 1000)
            ser = t.split("-")[0]
            if ser.endswith("D") and st == "greater" and m["fl"] is not None: dig.append((cents(m["fl"]), t))
            elif st == "between": buck.append((cents(m["fl"]), cents(m["cap"]), t))
            elif st == "less" and m["cap"] is not None: less.append((cents(m["cap"]) - 1, t))
            elif st == "greater" and m["fl"] is not None: great.append((cents(m["fl"]) + 1, t))
        for t in self.result:
            for s in ("yes", "no"): self.p(t, s)
        bas, pay, typ = [], [], []
        dig.sort()
        for i, (k1, t1) in enumerate(dig):                                    # mono
            for k2, t2 in dig[i + 1:i + 1 + MONO_W]:
                bas.append([(t1, "yes"), (t2, "no")]); pay.append(1.0); typ.append("mono")
        left = {}; right = {}; bylo = {lo: (hi, t) for lo, hi, t in buck}
        for k, t in dig: left.setdefault(k, []).append(((t, "no"), "d")); right.setdefault(k + 1, []).append(((t, "yes"), "d"))
        for hi, t in less: left.setdefault(hi, []).append(((t, "yes"), "l"))
        for lo, t in great: right.setdefault(lo, []).append(((t, "yes"), "g"))
        for h, lps in left.items():                                           # rvt partitions
            x, chain = h + 1, []
            for _ in range(MAXMID + 1):
                for rp, rk in right.get(x, []):
                    for lp, lk in lps:
                        if lk == "l" and rk == "g": continue
                        if lp[0] == rp[0]: continue
                        legs = [lp] + [(tb, "yes") for tb in chain] + [rp]
                        bas.append(legs); pay.append(1.0); typ.append("rvt_buy")
                        bas.append([(tt, "no" if s == "yes" else "yes") for tt, s in legs]); pay.append(float(len(legs) - 1)); typ.append("rvt_opp")
                if x not in bylo: break
                hi, tb = bylo[x]; chain.append(tb); x = hi + 1
        self.rs = []                                                          # rsum: complete range partitions
        if less and great and buck:
            x = less[0][0] + 1; seq = [less[0][1]]
            while x in bylo: hi, tb = bylo[x]; seq.append(tb); x = hi + 1
            if x == great[0][0]:
                seq.append(great[0][1])
                self.rs = [([(t, "yes") for t in seq], 1.0, "rsum_yes"), ([(t, "no") for t in seq], float(len(seq) - 1), "rsum_no")]
        n = len(self.plist); W = max([len(b) for b in bas] + [1])
        self.B = np.full((len(bas), W), n, dtype=np.int32)
        for i, b in enumerate(bas): self.B[i, :len(b)] = [self.pos[x] for x in b]
        self.legs = bas + [r[0] for r in self.rs]; self.pay = np.array(pay + [r[1] for r in self.rs]); self.typ = typ + [r[2] for r in self.rs]
        self.RS = [np.array([self.pos[x] for x in r[0]], dtype=np.int32) for r in self.rs]
        self.C = np.full(n + 1, MISSING); self.C[n] = 0.0; self.A = np.zeros(n + 1); self.S = np.zeros(n + 1); self.S[n] = 1e18
        self.open = {}; self.last = -10 ** 18; self.dirty = False; self.first = None; self.lastseen = None

    def p(self, t, s):
        k = (t, s)
        if k not in self.pos: self.pos[k] = len(self.plist); self.plist.append(k)
        return self.pos[k]

    def costs(self):
        tot = self.C[self.B].sum(1) if len(self.B) else np.zeros(0)
        if self.RS: tot = np.concatenate([tot, [self.C[ix].sum() for ix in self.RS]])
        return tot


def asks(book, side):
    b = book[1] if side == "yes" else book[0]
    return sorted((round(1 - p, 4), q) for p, q in b.items() if q > 1e-9)


def bids(book, side):
    b = book[0] if side == "yes" else book[1]
    return sorted(((p, q) for p, q in b.items() if q > 1e-9), reverse=True)


def walk(levels, qty, lim=None):
    """whole contracts: fill up to qty from levels (price, size) within lim; returns (n, value, raw fee)."""
    avail = 0.0
    for p, sz in levels:
        if lim is not None and p > lim + 1e-9: break
        avail += sz
    n = min(int(qty), int(math.floor(avail + 1e-6)))
    got, val, fr = 0, 0.0, 0.0; rem = float(n)
    for p, sz in levels:
        if rem <= 1e-9: break
        take = min(sz, rem); val += p * take; fr += raw_fee(p, take); rem -= take
    return n, val, fr


def records(paths):
    """yield (rx_ns, line) merged across files by receive time."""
    def gen(fn):
        with gzip.open(fn, "rb") as fh:
            for ln in fh:
                try: yield int(ln[6:ln.index(b",")]), ln
                except ValueError: continue
    return heapq.merge(*[gen(f) for f in paths], key=lambda x: x[0])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--meta"); ap.add_argument("--control")
    ap.add_argument("files", nargs="+"); a = ap.parse_args()
    meta = Meta(a.meta); keys = {}; t2k = {}; books = {}; pend = []; seqn = [0]; span = [None, None]
    episodes = []; snaps = []; snap_last = {}
    st = {(L, C): dict(cool={}, locked=[], execs=[]) for L in LATS for C in CAPS}
    ctrl = []
    if a.control:
        import csv
        for r in csv.DictReader(open(a.control)):
            ctrl.append(dict(r, u=int(r["u_ms"]), n=int(r["n"]), legs=json.loads(r["legs"]), L=int(r["lat"]), C=float(r["cap"])))
        ctrl.sort(key=lambda r: r["u"])
    ci = [0]

    def push(due, kind, obj): seqn[0] += 1; heapq.heappush(pend, (due, seqn[0], kind, obj))
    def book(t): return books.get(t, ({}, {}))

    def key_for(t, ser_asset):
        if t in t2k: return t2k[t]
        sfx = t.split("-")[1]; kn = f"{ser_asset}|{sfx}"
        if kn not in keys:
            mk = []
            for ser in (f"KX{ser_asset}D", f"KX{ser_asset}"): mk += meta.event(f"{ser}-{sfx}")
            keys[kn] = Key(kn, mk)
            for m in mk: t2k[m["ticker"]] = keys[kn]
        return t2k.get(t)

    def start_exec(L, C, legs, n, lim, t0, tag, close_ms, det_sz):
        order = sorted(range(len(legs)), key=lambda i: (det_sz[i], i))
        ex = dict(L=L, C=C, legs=legs, n=n, q=n, step=0, order=order, lim=lim, fills=[None] * len(legs), held=[0] * len(legs),
                  unw=[], t0=t0, tag=tag, close_ms=close_ms)
        push(t0 + L, "leg", ex); return ex

    def do_task(kind, x, now):
        if kind == "leg":
            j = x["step"]; i = x["order"][j]; t, s = x["legs"][i]; lim = x["lim"][i]
            got, val, fr = walk(asks(book(t), s), x["q"], lim) if lim is not None else (0, 0.0, 0.0)
            x["fills"][i] = [got, val, fee_c(fr) if got else 0.0, now]
            if got < x["q"]:
                for k in x["order"][:j]:
                    exq = x["held"][k] - got
                    if exq > 0: push(now + x["L"], "unwind", dict(x=x, i=k, qty=exq)); x["held"][k] = got
                x["q"] = got
            x["held"][i] = got; x["step"] += 1
            if x["q"] > 0 and x["step"] < len(x["legs"]): push(now + x["L"], "leg", x)
        elif kind == "unwind":
            xx, i, qty = x["x"], x["i"], x["qty"]; t, s = xx["legs"][i]
            got, rev, fr = walk(bids(book(t), s), qty)
            xx["unw"].append([i, qty, got, rev, fee_c(fr) if got else 0.0, now])
            if got < qty: xx["held"][i] += qty - got                       # unsold: held to settlement

    def top_update(t, K):
        bk = books[t]
        for side, other in (("yes", 1), ("no", 0)):
            b = bk[other]; ix = K.pos[(t, side)]
            if b:
                pb = max(b); a_ = round(1 - pb, 4); K.A[ix] = a_; K.C[ix] = leg_cost(a_); K.S[ix] = b[pb]
            else: K.A[ix] = 0; K.C[ix] = MISSING; K.S[ix] = 0
        K.dirty = True

    def evaluate(K, ts):
        tot = K.costs(); gap = np.nonzero(tot < K.pay - 1e-9)[0]; now = set(gap.tolist())
        for b in list(K.open):
            if b not in now: e = K.open.pop(b); e[3] = ts
        new = []
        for b in now:
            if b in K.open: continue
            legs = K.legs[b]; ix = [K.pos[x] for x in legs]
            det_a = [float(K.A[i]) for i in ix]; det_sz = [float(K.S[i]) for i in ix]
            edge = float(K.pay[b] - tot[b]); n = min(NMAX, int(math.floor(min(det_sz) + 1e-9)))
            while n >= 1 and sum(p * n + fee_c(raw_fee(p, n)) for p in det_a) >= K.pay[b] * n - 1e-9: n -= 1
            e = [K.name, b, ts, None, K.typ[b], edge, len(legs), min(det_sz), max(n, 0), json.dumps(legs), json.dumps(det_a), json.dumps(det_sz), float(K.pay[b])]
            K.open[b] = e; episodes.append(e); new.append(e)
        if a.control: return
        for e in sorted(new, key=lambda z: -z[5]):
            if e[8] < 1: continue
            legs = json.loads(e[9]); det_a = json.loads(e[10]); det_sz = json.loads(e[11]); pay = e[12]
            tk = [t for t, _ in legs]
            setc = sum(leg_cost(p) for p in det_a)
            for (L, C), S in st.items():
                if any(S["cool"].get(t, -1) > ts for t in tk): continue
                S["locked"] = [(r, v) for r, v in S["locked"] if r > ts]
                free = C - sum(v for _, v in S["locked"])
                n = min(e[8], int(math.floor(free / setc + 1e-9)))
                while n >= 1 and sum(p * n + fee_c(raw_fee(p, n)) for p in det_a) >= pay * n - 1e-9: n -= 1
                if n < 1: continue
                for t in tk: S["cool"][t] = ts + COOL_MS
                S["locked"].append((K.close_ms or ts + 3600e3, n * setc))
                ex = start_exec(L, C, legs, n, det_a, ts, dict(key=K.name, basket=int(e[1]), typ=e[4], edge=e[5], pay=pay), K.close_ms, det_sz)
                S["execs"].append(ex)

    t_start = time.time(); nl = 0
    for rx, ln in records(a.files):
        nl += 1
        i = ln.find(b'"market_ticker":"')
        if i < 0: continue
        j = ln.find(b"-", i + 17); pre = ln[i + 17:j + 1]
        if pre not in SERIES: continue
        if b'"orderbook_' not in ln: continue
        d = loads(ln)["m"]; m = d.get("msg") or {}; t = m.get("market_ticker", ""); ty = d.get("type")
        ts = m.get("ts_ms") or d.get("sending_ts_ms") or rx // 10 ** 6
        if span[0] is None: span[0] = ts
        span[1] = ts
        while pend and pend[0][0] <= ts:
            due, _, kind, obj = heapq.heappop(pend); do_task(kind, obj, due)
        while ci[0] < len(ctrl) and ctrl[ci[0]]["u"] <= ts:              # control attempts due: limits = asks displayed now
            r = ctrl[ci[0]]; ci[0] += 1
            lim = []; szs = []
            for tt, s in r["legs"]:
                al = asks(book(tt), s); lim.append(al[0][0] if al else None); szs.append(al[0][1] if al else 0.0)
            K0 = t2k.get(r["legs"][0][0])
            ex = start_exec(r["L"], r["C"], r["legs"], r["n"], lim, r["u"], dict(r=r["id"]), K0.close_ms if K0 else None, szs)
            st[(r["L"], r["C"])]["execs"].append(ex)
        asset, _ = SERIES[pre]; K = key_for(t, asset)
        if K is None: continue
        if ty == "orderbook_snapshot":
            books[t] = ({float(p): float(q) for p, q in m.get("yes_dollars_fp", [])}, {float(p): float(q) for p, q in m.get("no_dollars_fp", [])})
        elif t in books:
            b = books[t][0 if m.get("side") == "yes" else 1]; p = float(m["price_dollars"]); b[p] = b.get(p, 0.0) + float(m["delta_fp"])
            if b[p] <= 1e-9: b.pop(p)
        else: continue
        if K.first is None: K.first = ts
        K.lastseen = ts
        top_update(t, K)
        if pre in (b"KXBTCD-", b"KXETHD-") and ts - snap_last.get(t, 0) >= 60000:
            snap_last[t] = ts; bk = books[t]
            yb = max(bk[0]) if bk[0] else None; nb = max(bk[1]) if bk[1] else None
            snaps.append((t, ts, yb, None if nb is None else round(1 - nb, 4)))
        if not a.control and ts - K.last >= EVAL_MS and K.dirty:
            K.last = ts; K.dirty = False; evaluate(K, ts)
    while pend:                                            # past the end of the recording: nothing fills, remainders held
        due, _, kind, obj = heapq.heappop(pend)
        if kind == "leg":
            j = obj["step"]; i = obj["order"][j]; obj["fills"][i] = [0, 0.0, 0.0, due]
            obj["q"] = 0
        elif kind == "unwind": obj["x"]["unw"].append([obj["i"], obj["qty"], 0, 0.0, 0.0, due]); obj["x"]["held"][obj["i"]] += obj["qty"]
    meta.save()

    def value(t, s):
        K = t2k.get(t); r = K.result.get(t, "") if K else ""
        if r in ("yes", "no"): return (1.0 if r == s else 0.0), True
        bl = bids(book(t), s); return (bl[0][0] if bl else 0.0), False

    import csv
    rows = []
    for (L, C), S in st.items():
        for ex in S["execs"]:
            cost = sum(f[1] for f in ex["fills"] if f); fees = sum(f[2] for f in ex["fills"] if f)
            urev = sum(u[3] for u in ex["unw"]); ufee = sum(u[4] for u in ex["unw"])
            sv, settled = 0.0, True
            for i, (t, s) in enumerate(ex["legs"]):
                if ex["held"][i]:
                    v, ok = value(t, s); sv += v * ex["held"][i]; settled &= ok
            filled = [f[0] if f else 0 for f in ex["fills"]]
            status = "complete" if all(x == ex["n"] for x in filled) else ("nofill" if max(filled) == 0 else "legged")
            rows.append(dict(lat=L, cap=C, t_ms=ex["t0"], n=ex["n"], q=ex["q"], status=status, pnl=round(sv + urev - cost - fees - ufee, 6),
                             cost=cost, fees=fees + ufee, unwind_rev=urev, settle_val=sv, settled=settled, close_ms=ex["close_ms"],
                             legs=json.dumps(ex["legs"]), lim=json.dumps(ex["lim"]), fills=json.dumps(ex["fills"]), unw=json.dumps(ex["unw"]),
                             **ex["tag"]))
    out = a.out
    if a.control:
        with open(out + "_control.csv", "w", newline="") as fh:
            if rows: w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    else:
        with open(out + "_attempts.csv", "w", newline="") as fh:
            if rows: w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        with open(out + "_episodes.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["key", "basket", "t0", "t1", "typ", "edge", "nlegs", "min_size", "n_exec", "legs", "det_a", "det_sz", "pay"])
            w.writerows(episodes)
        with open(out + "_keys.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["key", "first", "last", "close_ms", "nbaskets"])
            for K in keys.values(): w.writerow([K.name, K.first, K.lastseen, K.close_ms, len(K.legs)])
        with open(out + "_snap.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["ticker", "ts", "yes_bid", "yes_ask"]); w.writerows(snaps)
    json.dump(dict(first_ms=span[0], last_ms=span[1], files=[os.path.basename(f) for f in a.files], lines=nl), open(out + "_span.json", "w"))
    print("done", round(time.time() - t_start), "s lines", nl, "episodes", len(episodes), "attempts/controls", len(rows), flush=True)


if __name__ == "__main__":
    main()
