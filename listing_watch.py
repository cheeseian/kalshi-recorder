"""New-listing watcher (H14 / H150 prospective). Read-only, public API, never orders.

Each run: GET /series (all ~18k), diff against the previous state on the data branch, and probe the fast series
(15-minute, hourly, daily crypto, plus every new series) for open markets, so a series that existed empty and gets its
first markets (KXTON15M-style pre-listings) or comes back after >= 3 days without markets is caught too.
Flags new series by category, frequency and ticker pattern. A flagged crypto series, or a fast financial/commodity
series, is appended to extra_series.txt as `!SERIES  # auto <date> ...` (pre-subscribed before each open, so the L2
recorder has it from its first windows; slim_raw keeps auto series' windows in full for 60 days), within the ws_book
per-series listing limit (<= MAX_OPEN open markets; bigger ladders belong in extra_ladders.txt with a strike band).
Every event goes to <state>/listings/new_listings.jsonl (state: listings/series_state.json) with the frozen rule that would apply (strategies/H150 spec in
kalshi-edge); one summary line per run to <state>/listings/runs.jsonl.

Usage: listing_watch.py STATE_DIR [--extra extra_series.txt] [--record-yml .github/workflows/record.yml] [--no-auto]
                        [--seed old_series.json --log-only]   (seed: report vs an older /series dump, no auto-add)"""
import argparse, datetime, gzip, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pub_api import get

HERE = os.path.dirname(os.path.abspath(__file__))
FAST_FREQ = ("fifteen_min", "hourly")
FIN_CATS = ("Financials", "Economics", "Commodities")
COINS = ("BTC", "ETH", "SOL", "XRP", "DOGE", "BNB", "HYPE", "ZEC", "NEAR", "TON", "ADA", "BCH", "LTC", "AVAX", "LINK",
         "DOT", "SHIB", "PEPE", "SUI", "TRX", "XLM", "APT", "ARB", "OP", "UNI", "AAVE", "ATOM", "FIL", "ETC", "XMR")
NOT_COIN = ("CRYPTOLEAD", "CRYPTOCOMP")       # multi-asset 15M series: no single spot feed
MAX_OPEN = 200            # ws_book lists each extra series with limit=1000; keep auto series far below, ladders go to extra_ladders
MAX_ADD_RUN, MAX_AUTO = 6, 40
AUTO_DAYS = 60            # slim_raw keeps an auto series' windows in full this long; re-added if missing within this window
RELIST_GAP_S = 3 * 86400


def now_iso(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def classify(s):
    t, cat, freq = s["ticker"], s.get("category") or "", s.get("frequency") or ""
    tags = " ".join(s.get("tags") or []) + " " + " ".join(s.get("categories") or [])
    pat = "15m" if re.search(r"(5|10|15|30)M(TEST)?$", t) else "hourly" if re.search(r"(1H|HOURLY|H)$", t) and freq == "hourly" \
        else "daily_ladder" if re.search(r"D$", t) and freq == "daily" else ""
    crypto = cat == "Crypto" or ("Crypto" in tags and cat in FIN_CATS) or (cat == "" and any(c in t[2:] for c in COINS if len(c) >= 3))
    fast = freq in FAST_FREQ or pat == "15m" or (freq == "daily" and crypto)
    fin = cat in FIN_CATS
    prio = ("fast_" if fast else "") + ("crypto" if crypto else "financial" if fin else "other")
    return dict(fast=fast, crypto=crypto, financial=fin, pattern=pat, test="TEST" in t, priority=prio)


def frozen_rule(s, fl):
    """Which pre-registered rule a new listing would be evaluated under (strategies/H150_new_listing_prosp/spec.md)."""
    t, freq = s["ticker"], s.get("frequency")
    m = re.fullmatch(r"KX([A-Z]{2,6})15M", t)
    if fl["test"]: return dict(rule="none", note="TEST series")
    if freq == "fifteen_min" and fl["crypto"] and m and m.group(1) not in NOT_COIN:
        return dict(rule="H150 = H14 frozen H2 fair-value taker (edge 4c, slip 1c, 10 ct, decision s 30-835, fills <= 2 s, "
                         "lat 0.2/0.4/0.8 s); H11 opening (s 0-29) reported alongside",
                    spot_symbol=m.group(1) + "USDT", spot_source="Binance 1 s klines/aggTrades (retroactive, data.binance.vision)")
    if freq == "fifteen_min":
        return dict(rule="none (record only)", note="H2/H11 need a free 1 s underlying; none for this asset (H14-FX killed on minute candles)")
    if fl["crypto"] and freq in ("hourly", "daily"):
        return dict(rule="none (record only)", note="H2/H11 are frozen on 15-minute windows; hourly/daily crypto not pre-registered")
    return dict(rule="none")


def recorded_series(extra_fn, record_yml):
    rec, noauto, auto = set(), set(), {}
    if os.path.exists(record_yml):
        txt = open(record_yml).read(); m = re.search(r"SERIES: >-\n((?:\s{4}.*\n)+)", txt)
        if m: rec |= set(m.group(1).split())
    if os.path.exists(extra_fn):
        for ln in open(extra_fn):
            body, _, com = ln.partition("#"); s = body.strip().lstrip("!")
            if s: rec.add(s)
            mm = re.match(r"\s*auto (\d{4}-\d{2}-\d{2})", com)
            if s and mm: auto[s] = mm.group(1)
            mm = re.match(r"#\s*noauto\s+(\S+)", ln.strip())
            if mm: noauto.add(mm.group(1))
    return rec, noauto, auto


def n_open(ticker):
    try: return len(get("/markets", {"series_ticker": ticker, "status": "open", "limit": MAX_OPEN + 1}).get("markets") or [])
    except Exception as e: print("probe fail", ticker, e, flush=True); return None


def load_seed(fn):
    d = json.load(open(fn)); d = d.get("series", d) if isinstance(d, dict) else d
    return {s["ticker"]: [s.get("category"), s.get("frequency"), "seed", s.get("title")] for s in d}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("state_dir")
    ap.add_argument("--extra", default=os.path.join(HERE, "extra_series.txt"))
    ap.add_argument("--record-yml", default=os.path.join(HERE, ".github/workflows/record.yml"))
    ap.add_argument("--no-auto", action="store_true"); ap.add_argument("--seed"); ap.add_argument("--log-only", action="store_true")
    a = ap.parse_args()
    d = os.path.join(a.state_dir, "listings"); os.makedirs(d, exist_ok=True)
    sfn = os.path.join(d, "series_state.json"); ts = now_iso(); today = ts[:10]   # plain JSON, one entry per line: git deltas stay small
    series = get("/series").get("series") or []
    if len(series) < 15000:
        print(f"only {len(series)} series returned; skipping the diff (API hiccup?)"); sys.exit(1)
    cur = {s["ticker"]: s for s in series}
    if a.seed: st = {"series": load_seed(a.seed), "act": {}, "baseline": "seed:" + os.path.basename(a.seed)}
    elif os.path.exists(sfn): st = json.load(open(sfn))
    elif os.path.exists(sfn + ".gz"): st = json.load(gzip.open(sfn + ".gz", "rt"))   # first-run format
    else: st = None
    baseline = st is None
    if baseline: st = {"series": {}, "act": {}, "baseline": ts}
    old = st["series"]; act = st["act"]
    new = [t for t in cur if t not in old] if not baseline else []
    removed = [t for t in old if t not in cur] if not baseline else []
    rec, noauto, auto_now = recorded_series(a.extra, a.record_yml)

    # probe fast series (and every new one) for open markets
    probe = sorted(({t for t, s in cur.items() if s.get("frequency") in FAST_FREQ or (s.get("frequency") == "daily" and classify(s)["crypto"])}
                    if not a.seed else set()) | set(new))   # seed report: probe only the new series
    events = []
    counts = {}
    print(f"{len(cur)} series, {len(new)} new, probing {len(probe)}", flush=True)
    for k, t in enumerate(probe):
        if k % 50 == 0: print("probe", k, flush=True)
        n = n_open(t)
        if n is None: continue
        counts[t] = n; prev = act.get(t)    # [n_open, last_active_ts, first_open_ts]
        if n > 0:
            if prev is not None and t not in new and not baseline and not a.seed:
                if prev[2] is None: events.append(("first_markets", t))
                elif prev[1] and (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(prev[1][:10])).days * 86400 >= RELIST_GAP_S:
                    events.append(("relisted", t))
            act[t] = [1, today, (prev[2] if prev and prev[2] else (ts if not baseline else "baseline"))]   # [active, last active day, first open]
        else:
            act[t] = [0, prev[1][:10] if prev and prev[1] else None, prev[2] if prev else None]
    events = [("new_series", t) for t in new] + events + [("removed_series", t) for t in removed]

    # auto-add flagged series to extra_series.txt
    n_auto_live = sum(1 for dt in auto_now.values() if (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(dt)).days < AUTO_DAYS)
    adds, log = [], []
    for ev, t in events:
        s = cur.get(t) or {"ticker": t, "category": (old.get(t) or [None])[0], "frequency": (old.get(t) or [None, None])[1]}
        fl = classify(s); rule = frozen_rule(s, fl); n = counts.get(t)
        r = dict(ts=ts, event=ev, series=t, title=s.get("title"), category=s.get("category"), frequency=s.get("frequency"),
                 tags=s.get("tags"), exchange_index=s.get("exchange_index"), fee_type=s.get("fee_type"), n_open=n,
                 n_open_capped=n is not None and n > MAX_OPEN, **fl, **rule, already_recorded=t in rec)
        want = ev != "removed_series" and (fl["crypto"] or (fl["fast"] and fl["financial"])) and not fl["test"]
        if want:
            why = None
            if t in rec: why = "already recorded"
            elif t in noauto: why = "noauto in extra_series.txt"
            elif n is None: why = "open-market probe failed"
            elif n > MAX_OPEN: why = f"> {MAX_OPEN} open markets (ws_book per-series limit): add to extra_ladders.txt with a strike band by hand"
            elif a.no_auto or a.log_only or a.seed: why = "auto disabled (--no-auto/--log-only)"
            elif len(adds) >= MAX_ADD_RUN or n_auto_live + len(adds) >= MAX_AUTO: why = f"auto cap ({MAX_ADD_RUN}/run, {MAX_AUTO} live)"
            if why: r["auto_added"] = False; r["auto_skip"] = why
            else:
                r["auto_added"] = True; adds.append((t, f"{ev} {s.get('category')} {s.get('frequency')}"))
        else: r["auto_added"] = False
        log.append(r)

    # re-add auto series that went missing from extra_series.txt (e.g. a lost push), within AUTO_DAYS
    for t, info in (st.get("auto") or {}).items():
        if t not in rec and t not in noauto and t not in [x for x, _ in adds] and not (a.no_auto or a.log_only or a.seed) \
                and (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(info["date"])).days < AUTO_DAYS:
            adds.append((t, info["why"] + " (re-added)"))
    if adds:
        with open(a.extra, "a") as f:
            if not any(l.startswith("# auto-added by listing_watch") for l in open(a.extra)):
                f.write("# auto-added by listing_watch.py (new fast/crypto listings; '!' = pre-subscribe before each open; add '# noauto SERIES' to stop)\n")
            for t, why in adds: f.write(f"!{t}  # auto {today} {why}\n")
        st.setdefault("auto", {}).update({t: {"date": (st.get("auto") or {}).get(t, {}).get("date", today), "why": why} for t, why in adds})

    for t in new: s = cur[t]; old[t] = [s.get("category"), s.get("frequency"), ts, s.get("title")]
    if baseline:
        for t, s in cur.items(): old[t] = [s.get("category"), s.get("frequency"), "baseline", s.get("title")]
    for t in removed: old.pop(t, None); act.pop(t, None)
    if a.seed:   # seed mode: report only, keep the real state untouched
        out = os.path.join(d, f"backfill_{today}.jsonl")
        with open(out, "w") as f:
            for r in log: f.write(json.dumps(r) + "\n")
        print("seed report ->", out)
    else:
        with open(os.path.join(d, "new_listings.jsonl"), "a") as f:
            for r in log: f.write(json.dumps(r) + "\n")
        with open(sfn, "w") as f: json.dump(st, f, sort_keys=True, indent=0, separators=(",", ":"))
        if os.path.exists(sfn + ".gz"): os.remove(sfn + ".gz")
        summ = dict(ts=ts, n_series=len(cur), baseline=baseline, probed=len(counts), active_fast=sum(1 for n in counts.values() if n),
                    new=len(new), removed=len(removed), first_markets=sum(e == "first_markets" for e, _ in events),
                    relisted=sum(e == "relisted" for e, _ in events),
                    flagged_fast_or_crypto=sum(1 for r in log if r["event"] != "removed_series" and (r["fast"] or r["crypto"])),
                    auto_added=[t for t, _ in adds])
        with open(os.path.join(d, "runs.jsonl"), "a") as f: f.write(json.dumps(summ) + "\n")
        print(json.dumps(summ))
    for r in log:
        print(r["event"], r["series"], r["category"], r["frequency"], r["priority"], "n_open", r["n_open"],
              "auto" if r.get("auto_added") else r.get("auto_skip", ""), "|", r["rule"][:40])


if __name__ == "__main__":
    main()
