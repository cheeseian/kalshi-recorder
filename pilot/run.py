"""Live micro pilot runner (H149 + H146). One process per GitHub Actions run; ends at the next chain boundary.

Mode: LIVE only when the pilot credentials (KALSHI_PILOT_KEY_ID / KALSHI_PILOT_PRIVATE_KEY) are set AND the repo file
pilot/LIVE exists on main AND no stop is set. Otherwise DRY-RUN: decisions and intended orders are logged, nothing is
sent to Kalshi. Stop: the repo file pilot/STOP on main, or env PILOT_STOP=1 (repo variable), cancels every pilot order
(prefixes h149- / h146- only) and exits. The flags are re-read from origin/main every FLAG_POLL_S.

Usage: python pilot/run.py --data DIR [--repo DIR] [--until-boundary | --minutes N] [--no-push]
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import ET, Ledger, Store, Trader, et_date, iso, now_ts, parse_ts, rebuild, PILOT_START  # noqa: E402
from h146 import H146  # noqa: E402
from h149 import H149  # noqa: E402
from kx import Kalshi  # noqa: E402
from spot import Spot  # noqa: E402

FILL_POLL_S, FLAG_POLL_S, FLUSH_S, TICK_S = 30, 120, 600, 5
# Chain boundaries (ET wall clock). A run ends at the first boundary >= 20 min after it starts, so the H149 window
# (13:00-17:00 ET) always sits inside one run and no 30 s cancel check is lost to a runner hand-over. Every boundary
# falls mid-hour (:10 or :30; 03:50 and 08:00 until 2026-12-31), so the next run, up ~25 s after the old one ends,
# is long up before the next H146 hourly quote at H + 1 min; the hour already quoted is not quoted again (H146.restore).
BOUNDARIES_ET = [(3, 30), (8, 30), (12, 30), (17, 10), (22, 30)]


def next_boundary(start):
    d0 = dt.datetime.fromtimestamp(start, ET).date()
    for add in range(3):
        d = d0 + dt.timedelta(days=add)
        for h, m in BOUNDARIES_ET:
            b = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=ET).timestamp()
            if b >= start + 20 * 60:
                return b
    return start + 5 * 3600


def git(repo, *args, check=False):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=check)


def read_flags(repo, fetch=True):
    """(stop, live) from origin/main (fresh fetch) falling back to the working tree."""
    stop_env = os.environ.get("PILOT_STOP", "").strip().lower() in ("1", "true", "yes", "stop")
    if repo and fetch:
        r = git(repo, "fetch", "-q", "--depth=1", "origin", "main")
        if r.returncode == 0:
            has = lambda p: git(repo, "cat-file", "-e", f"FETCH_HEAD:{p}").returncode == 0  # noqa: E731
            return stop_env or has("pilot/STOP"), has("pilot/LIVE")
    base = repo or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return stop_env or os.path.exists(os.path.join(base, "pilot/STOP")), os.path.exists(os.path.join(base, "pilot/LIVE"))


def push(data_dir, msg):
    git(data_dir, "add", "-A", "events", "summary", "state.json")
    if git(data_dir, "diff", "--cached", "--quiet").returncode == 0:
        return
    git(data_dir, "commit", "-qm", msg)
    for _ in range(4):
        if git(data_dir, "push", "-q", "origin", "HEAD:pilot-data").returncode == 0:
            return
        git(data_dir, "pull", "-q", "--rebase", "origin", "pilot-data")
        time.sleep(3)


class Runner:
    def __init__(self, data_dir, repo, k=None, spot=None, push_enabled=True, flags=None):
        self.data_dir, self.repo, self.push_enabled = data_dir, repo, push_enabled
        self.k = k or Kalshi()
        self.spot = spot or Spot()
        self.flags = flags or (lambda fetch=True: read_flags(repo, fetch))
        stop, live_file = self.flags(True)
        self.creds = self.k.authed
        self.live = bool(self.creds and live_file and not stop)
        self.store = Store(data_dir, mode="live" if self.live else "dry")
        self.ledger = Ledger()
        self.tr = Trader(self.k, self.ledger, self.store, live=self.live)
        self.h149 = H149(self.k, self.spot, self.ledger, self.tr, self.store, self.creds)
        self.h146 = H146(self.k, self.spot, self.ledger, self.tr, self.store, self.creds)
        self.store.log("start", creds=self.creds, live_file=live_file, stop=stop, live=self.live,
                       why_dry=None if self.live else ("no credentials" if not self.creds else "pilot/LIVE absent" if not live_file else "STOP set"),
                       run_id=os.environ.get("GITHUB_RUN_ID"))
        evs, orphans = rebuild(self.store, self.ledger, self.k, self.creds)
        self.h149.restore(evs)
        self.h146.restore(evs)
        self.seen_fills = {e.get("fill_id") for e in evs if e["kind"] == "fill_seen"}
        for ko in orphans:                         # pilot-prefixed orders the log does not know: cancel them
            from core import pilot_of
            p = pilot_of(ko.get("client_order_id"))
            self.ledger.add_order(dict(order_id=ko["order_id"], pilot=p, kind="unknown", ticker=ko.get("ticker"), event=None,
                                       side="?", action="?", price=0.0, count=0.0, remaining=1.0, coid=ko.get("client_order_id"),
                                       placed_ts=parse_ts(ko.get("created_time")), status="resting", mode="live"))
            self.store.log("orphan", pilot=p, order_id=ko["order_id"], ticker=ko.get("ticker"), coid=ko.get("client_order_id"))
            if self.creds:
                self.tr.live = True
                self.tr.cancel(ko["order_id"], "orphan pilot order (not in the pilot log)")
                self.tr.live = self.live
        self.handle_new_fills()                    # fills that arrived while no run was up
        self.store.log("rebuilt", orders=len(self.ledger.orders), fills=len(self.ledger.fills),
                       h149=self.h149.status(now_ts()), h146=self.h146.status(now_ts()))
        if stop:
            self.stop("STOP flag at start")

    # ---------------- stop
    def stop(self, why):
        self.tr.stopped = True
        self.store.log("stop", reason=why)
        if self.creds:
            self.tr.live = True                    # cancelling is always allowed when we have credentials
        self.tr.cancel_all(reason="global stop: " + why)

    # ---------------- fills
    def sync_fills(self):
        if not self.creds:
            return
        try:
            ks = self.k.fills(max(parse_ts(PILOT_START), now_ts() - 3 * 86400))
        except Exception as e:  # noqa: BLE001
            self.store.log("error", where="fills", error=repr(e)[:300]); return
        for kf in ks:
            f = self.ledger.kalshi_fill(kf)
            if f:
                self.ledger.add_fill(f)
        try:                                       # refresh statuses of our live resting orders
            rest = {o["order_id"]: o for o in self.k.resting_orders()}
            for o in self.ledger.open_orders():
                if o.get("mode") != "live":
                    continue
                if o["order_id"] in rest:
                    self.ledger.apply_kalshi_order(rest[o["order_id"]])
                else:
                    ko = self.k.order(o["order_id"])
                    self.ledger.apply_kalshi_order(ko)
                    self.store.log("order_done", order_id=o["order_id"], pilot=o["pilot"], status=o.get("status"),
                                   remaining=o.get("remaining"), filled=o.get("filled"))
        except Exception as e:  # noqa: BLE001
            self.store.log("error", where="order status", error=repr(e)[:300])
        self.handle_new_fills()

    def handle_new_fills(self):
        for fid, f in sorted(self.ledger.fills.items(), key=lambda kv: kv[1]["ts"] or 0):
            if fid in self.seen_fills:
                continue
            self.seen_fills.add(fid)
            self.store.log("fill_seen", fill_id=fid, pilot=f["pilot"], order_id=f["order_id"])
            (self.h149 if f["pilot"] == "h149" else self.h146).on_fill(f)

    # ---------------- summary
    def summary(self, now):
        d = et_date(now)
        evs = [e for e in self.store.events() if dt.datetime.fromtimestamp(e["t"], ET).date() == d]
        def day(pilot, kinds):
            return [e for e in evs if e.get("pilot") == pilot and e["kind"] in kinds]
        s149, s146 = self.h149.status(now), self.h146.status(now)
        out = {"date_et": str(d), "updated": iso(now), "mode": self.store.mode, "creds": self.creds, "stopped": self.tr.stopped,
               "h149": dict(s149, decisions_today=day("h149", {"h149_decision", "h149_missed"}),
                            level_hits_today=day("h149", {"h149_level_hit"}), fills_today=day("h149", {"fill"}),
                            settles_today=day("h149", {"settle"}), orders_today=day("h149", {"place", "cancel", "refused"})),
               "h146": dict(s146, fills_today=day("h146", {"fill"}),
                            orders_placed_today=len(day("h146", {"place"})), cancels_today=len(day("h146", {"cancel"})),
                            last_quote=next((e for e in reversed(evs) if e["kind"] == "h146_quote"), None))}
        self.store.write(f"summary/{d}.json", json.dumps(out, indent=1, default=str))
        md = self.summary_md(out)
        self.store.write(f"summary/{d}.md", md)
        self.store.write("summary/latest.md", md)
        self.store.write("state.json", json.dumps({"updated": iso(now), "mode": self.store.mode, "h149": s149, "h146": s146},
                                                  indent=1, default=str))

    @staticmethod
    def summary_md(o):
        a, b = o["h149"], o["h146"]
        L = [f"# Pilot daily summary {o['date_et']} (ET)", "",
             f"Updated {o['updated']}. Mode: **{o['mode'].upper()}**{' (STOPPED)' if o['stopped'] else ''}.", "",
             "## H149 far-OTM 5pm maker NO", "",
             f"- Kill: {a['kill'] or 'not triggered'}; rules {a['rules']}",
             f"- Realized P&L (cumulative): ${a['realized']:+.2f}; losing fills {a['losing_fills']}/3; filled orders {a['filled_orders']}/40",
             f"- At risk now: ${a['at_risk']:.2f} of ${a['cap']:.2f}; live since {a['live_start']}; duration over: {a['duration_over']}"]
        for e in a["decisions_today"]:
            if e["kind"] == "h149_missed":
                L.append(f"- {e['event']}: missed ({e.get('reason')})"); continue
            L.append(f"- {e['event']}{' (replay)' if e.get('replay') else ''}: S0 {e.get('S0')} sd {e.get('sd')} target {e.get('K_target')} "
                     f"K {e.get('K')} ({e.get('ticker')}) yes bid/ask {e.get('yes_bid')}/{e.get('yes_ask')} q {e.get('q')} "
                     f"size {e.get('size')} cancel level {e.get('cancel_level')} -> {e.get('action')} {e.get('reason') or ''}")
        for e in a["level_hits_today"]:
            L.append(f"- level hit {e['event']}: high {e['high']} >= {e['cancel_level']} at {e['ts']}")
        for e in a["fills_today"]:
            L.append(f"- FILL {e['ticker']} {e['side']} {e['count']} @ {e['price']} fee {e['fee']} at {e.get('fill_ts')}"
                     f"{' AFTER CANCEL LEVEL' if e.get('after_cancel_level') else ''}")
        for e in a["settles_today"]:
            L.append(f"- SETTLED {e['ticker']}: {e['result']}, P&L {e['pnl_ticker']:+.2f}, cumulative {e['realized_total']:+.2f}")
        L += ["", "## H146 dump catcher", "",
              f"- Kill: {b['kill'] or 'not triggered'}; rules {b['rules']}",
              f"- Realized P&L (cumulative): ${b['realized']:+.2f}; worst event {b['worst_event']}; fills {b['fills']}/40; "
              f"mean/ct {b['mean_realized_per_ct']}; print-throughs filled {b['printthroughs_filled']}/{b['printthroughs']}",
              f"- At risk now: ${b['at_risk']:.2f} of ${b['cap']:.2f}; open positions {len(b['open_positions'])}; live since {b['live_start']}; "
              f"duration over: {b['duration_over']}",
              f"- Today: {b['orders_placed_today']} bids placed, {b['cancels_today']} cancels"]
        for e in b["fills_today"]:
            L.append(f"- FILL {e.get('order_kind')} {e['ticker']} {e['side']} {e['count']} @ {e['price']} fee {e['fee']} at {e.get('fill_ts')}")
        q = b.get("last_quote")
        if q:
            L.append(f"- Last quote {q['hour']}: universe {q['n_universe']}, skipped {q['skipped']}, eligible {q['n_eligible']}, "
                     f"candidates {q['n_candidates']}, kept {q['kept']}, placed {q['placed']}, not placed (cap) {q['not_placed_cap']}, "
                     f"at risk {q['at_risk']}")
            for m in q["markets"]:
                bids = {s: v for s, v in m["bids"].items()}
                L.append(f"  - {m['ticker']} fair {m['fair']} ({m['days']} d) model {m['model_yes']}: {bids}")
        return "\n".join(L) + "\n"

    def flush(self, now, final=False):
        try:
            self.summary(now)
        except Exception as e:  # noqa: BLE001
            self.store.log("error", where="summary", error=repr(e)[:300])
        if self.push_enabled and self.store.dirty:
            push(self.data_dir, f"pilot {self.store.mode} {iso(now)}{' (end of run)' if final else ''}")
            self.store.dirty = False

    # ---------------- loop
    def run(self, end_ts):
        last = {"fill": 0, "flag": now_ts(), "flush": 0}
        while not self.tr.stopped:
            now = now_ts()
            if now >= end_ts:
                break
            try:
                if now - last["flag"] >= FLAG_POLL_S:
                    last["flag"] = now
                    stop, live_file = self.flags(True)
                    if stop:
                        self.stop("STOP flag")
                        break
                    if self.live and not live_file:
                        self.live = self.tr.live = False
                        self.store.mode = "dry"
                        self.store.log("mode", live=False, reason="pilot/LIVE removed: no new orders (cancels still run)")
                if now - last["fill"] >= FILL_POLL_S:
                    last["fill"] = now
                    self.sync_fills()
                self.h149.tick(now)
                self.h146.tick(now)
                if now - last["flush"] >= FLUSH_S:
                    last["flush"] = now
                    self.flush(now)
            except Exception as e:  # noqa: BLE001
                self.store.log("error", where="loop", error=repr(e)[:500], tb=traceback.format_exc()[-1500:])
                time.sleep(10)
            time.sleep(TICK_S)
        self.store.log("end", stopped=self.tr.stopped)
        self.flush(now_ts(), final=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="pilot-data checkout")
    ap.add_argument("--repo", default=None, help="repo checkout used to read pilot/STOP and pilot/LIVE from origin/main")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    r = Runner(a.data, a.repo, push_enabled=not a.no_push)
    start = now_ts()
    end = start + a.minutes * 60 if a.minutes is not None else next_boundary(start)
    r.store.log("plan", end=iso(end))
    if not r.tr.stopped:
        r.run(end)
    else:
        r.flush(now_ts(), final=True)
    with open(os.path.join(a.data, ".stopped"), "w") as f:
        f.write("1" if r.tr.stopped else "0")


if __name__ == "__main__":
    main()
