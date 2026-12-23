"""Liquidity-rewards watcher (H28-style data). Read-only, public API (GET /incentive_programs is unauthenticated),
never orders, no P&L evaluation.

Each run snapshots active + upcoming incentive programs and writes to <state>/lip/:
  programs/YYYY-MM.jsonl   each program once, when first seen: id, market/event/series, type, description, start, end,
                           period_reward (centi-cents, as Kalshi returns it) and $ per day, target size, discount, plus
                           the series' category/frequency and the market's strike type and class at first sight.
  current_ids.txt          ids listed by the latest run.
  hourly.jsonl             one line per run: active/upcoming counts, $/day by class, ids that appeared and ids that
                           vanished before their end date (with the registry this rebuilds the active set at any hour).
  fast/YYYY-MM-DD/HHMM.csv.gz  programs on fast books (15-minute / hourly series, crypto included) with top of book.
  thin/YYYY-MM-DD/HHMM.csv.gz  programs on thin ladders (strike markets in an event with >= LADDER_MIN programmed strikes,
                           and 24h volume < THIN_VOL, or yes spread >= THIN_SPREAD, or a one-sided book) with top of book.
  daily/YYYY-MM-DD.json    daily totals (rewritten each run): programs, $/day by class / category / description, top series.
With --full DIR, the whole snapshot (every program with its market quote) is also written there (90-day artifact).
Usage: lip_watch.py STATE_DIR [--series-state listings/series_state.json] [--full DIR]"""
import argparse, collections, csv, datetime, glob, gzip, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pub_api import get, paged

LADDER_MIN, THIN_VOL, THIN_SPREAD = 5, 100.0, 0.05
STRIKE_TYPES = ("greater", "less", "between", "greater_or_equal", "less_or_equal")
QCOLS = ["market_ticker", "status", "usd_per_day", "yes_bid", "yes_ask", "last", "volume_24h", "open_interest"]   # git copy: compact
FCOLS = ["ts", "id", "market_ticker", "event_ticker", "series_ticker", "status", "incentive_description", "start_date", "end_date",
         "period_reward", "usd_per_day", "target_size_fp", "discount_factor_bps", "category", "frequency", "cls", "yes_bid", "yes_ask",
         "no_bid", "no_ask", "last", "volume_24h", "open_interest", "strike_type", "floor_strike", "cap_strike", "close_time"]


def tsp(s): return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
def per_day(p): return p["period_reward"] / 1e4 / max((tsp(p["end_date"]) - tsp(p["start_date"])).total_seconds() / 86400, 1 / 24)
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def series_meta(state_fn):
    for fn, op in ((state_fn, open), (state_fn + ".gz", lambda x: gzip.open(x, "rt"))):
        if os.path.exists(fn):
            st = json.load(op(fn)); return {t: (v[0], v[1]) for t, v in st["series"].items()}
    return {s["ticker"]: (s.get("category"), s.get("frequency")) for s in get("/series").get("series") or []}


def write_csv_gz(fn, rows, cols=QCOLS):
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    with gzip.GzipFile(fn, "wb", mtime=0) as g, io.TextIOWrapper(g, newline="") as fo:
        w = csv.DictWriter(fo, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("state_dir"); ap.add_argument("--series-state"); ap.add_argument("--full")
    a = ap.parse_args(); d = os.path.join(a.state_dir, "lip"); os.makedirs(d, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc); ts = now.strftime("%Y-%m-%dT%H:%M:%SZ"); day = ts[:10]
    progs = {}
    for status in ("active", "upcoming"):
        for p in paged("/incentive_programs", "incentive_programs", {"status": status, "limit": 10000}):
            p["status"] = status; progs[p["id"]] = p
    if not progs: print("no programs returned"); sys.exit(1)
    meta = series_meta(a.series_state or os.path.join(a.state_dir, "listings", "series_state.json"))

    # market details, 100 tickers per request
    tick = sorted({p["market_ticker"] for p in progs.values()}); mk = {}
    nb = int(os.environ.get("LIP_MARKET_BATCHES", "0")) or None   # local smoke tests only: cap the /markets batches
    for i in range(0, len(tick), 100)[:nb]:
        try:
            for m in get("/markets", {"tickers": ",".join(tick[i:i + 100]), "limit": 1000}).get("markets") or []: mk[m["ticker"]] = m
        except Exception as e: print("markets batch fail", i, e, flush=True)
    per_event = collections.Counter(p["event_ticker"] for p in progs.values())

    rows = []
    for p in progs.values():
        m = mk.get(p["market_ticker"], {}); cat, freq = meta.get(p["series_ticker"], (None, None))
        yb, ya, v24 = f(m.get("yes_bid_dollars")), f(m.get("yes_ask_dollars")), f(m.get("volume_24h_fp"))
        fast = freq in ("fifteen_min", "hourly") or p["series_ticker"].endswith("15M")
        ladder = m.get("strike_type") in STRIKE_TYPES and per_event[p["event_ticker"]] >= LADDER_MIN
        one_sided = not yb or not ya or ya >= 1
        thin = ladder and ((v24 or 0) < THIN_VOL or one_sided or (ya - yb) >= THIN_SPREAD)
        cls = "fast" if fast else "thin_ladder" if thin else "ladder" if ladder else "other"
        rows.append(dict(p, category=cat, frequency=freq, usd_per_day=round(per_day(p), 4), cls=cls, crypto=cat == "Crypto",
                         ts=ts, yes_bid=yb, yes_ask=ya, no_bid=f(m.get("no_bid_dollars")), no_ask=f(m.get("no_ask_dollars")),
                         last=f(m.get("last_price_dollars")), volume_24h=v24, open_interest=f(m.get("open_interest_fp")),
                         strike_type=m.get("strike_type"), floor_strike=m.get("floor_strike"), cap_strike=m.get("cap_strike"),
                         close_time=m.get("close_time"), market_found=bool(m)))

    # registry of programs (static fields once) and appear/vanish diffs
    seen = {}   # rebuilt from the registry (no extra state file to churn in git)
    for fn in sorted(glob.glob(os.path.join(d, "programs", "*.jsonl"))):
        for ln in open(fn):
            try: r = json.loads(ln); seen[r["id"]] = r["end_date"]
            except (ValueError, KeyError): pass
    new = [r for r in rows if r["id"] not in seen]
    if new:
        os.makedirs(os.path.join(d, "programs"), exist_ok=True)
        with open(os.path.join(d, "programs", day[:7] + ".jsonl"), "a") as fo:
            for r in new:
                fo.write(json.dumps({k: r.get(k) for k in ("id", "market_ticker", "event_ticker", "series_ticker", "incentive_type",
                    "incentive_description", "start_date", "end_date", "period_reward", "usd_per_day", "target_size_fp",
                    "discount_factor_bps", "category", "frequency", "strike_type", "cls", "crypto", "status")} | {"first_seen": ts}) + "\n")
    cur_ids = {r["id"] for r in rows}
    cfn = os.path.join(d, "current_ids.txt")   # ids listed by the previous run (sorted text, small git deltas)
    prev = set(open(cfn).read().split()) if os.path.exists(cfn) else set()
    vanished = sorted(i for i in prev - cur_ids if i in seen and tsp(seen[i]) > now)   # gone before its end date
    open(cfn, "w").write("\n".join(sorted(cur_ids)) + "\n")

    act = [r for r in rows if r["status"] == "active"]
    by = lambda key, rs: {k: [n, round(v, 2)] for k, (n, v) in sorted(
        ((k, (sum(1 for r in rs if key(r) == k), sum(r["usd_per_day"] for r in rs if key(r) == k))) for k in {key(r) for r in rs}),
        key=lambda kv: -kv[1][1])}
    hourly = dict(ts=ts, active=len(act), upcoming=len(rows) - len(act), markets_found=sum(r["market_found"] for r in rows),
                  usd_per_day_active=round(sum(r["usd_per_day"] for r in act), 2), by_class=by(lambda r: r["cls"], act),
                  crypto=by(lambda r: r["frequency"], [r for r in act if r["crypto"]]),
                  new_ids=[r["id"] for r in new] if not len(new) == len(rows) else "all (first run)", vanished_ids=vanished)
    with open(os.path.join(d, "hourly.jsonl"), "a") as fo: fo.write(json.dumps(hourly) + "\n")
    hm = ts[11:13] + ts[14:16]
    for cls, sub in (("fast", "fast"), ("thin_ladder", "thin")):
        rs = sorted((r for r in rows if r["cls"] == cls), key=lambda r: r["market_ticker"])
        if rs: write_csv_gz(os.path.join(d, sub, day, hm + ".csv.gz"), rs)
    if a.full: write_csv_gz(os.path.join(a.full, f"lip_{day}T{hm}.csv.gz"), sorted(rows, key=lambda r: r["market_ticker"]), FCOLS)

    # daily totals: rebuilt from today's hourly lines
    hl = [json.loads(l) for l in open(os.path.join(d, "hourly.jsonl")) if l.startswith('{"ts": "' + day)]
    ser = collections.defaultdict(lambda: [0, 0.0, None, None])
    for r in act: s = ser[r["series_ticker"]]; s[0] += 1; s[1] += r["usd_per_day"]; s[2] = r["category"]; s[3] = r["cls"]
    daily = dict(day=day, runs=len(hl), last_run=ts, active_max=max(h["active"] for h in hl), active_last=len(act),
                 usd_per_day_active_last=hourly["usd_per_day_active"], by_class=hourly["by_class"],
                 by_category=by(lambda r: r["category"], act), by_description=by(lambda r: r["incentive_description"], act),
                 by_frequency=by(lambda r: r["frequency"], act), crypto=hourly["crypto"],
                 fast_programs=[[r["market_ticker"], r["usd_per_day"], r["end_date"]] for r in act if r["cls"] == "fast"],
                 new_programs_today=sum(len(h["new_ids"]) for h in hl if isinstance(h["new_ids"], list)),
                 vanished_today=sum(len(h["vanished_ids"]) for h in hl),
                 top_series=[[k, v[0], round(v[1], 2), v[2], v[3]] for k, v in sorted(ser.items(), key=lambda kv: -kv[1][1])[:25]],
                 note="usd_per_day = period_reward / 1e4 / period days (period_reward in centi-cents); target 1,000 ct, discount 0.5 typical")
    os.makedirs(os.path.join(d, "daily"), exist_ok=True)
    json.dump(daily, open(os.path.join(d, "daily", day + ".json"), "w"), indent=1)
    print(json.dumps({k: hourly[k] for k in ("ts", "active", "upcoming", "markets_found", "usd_per_day_active", "by_class", "crypto")}))
    print("new programs", len(new), "vanished", len(vanished))


if __name__ == "__main__":
    main()
