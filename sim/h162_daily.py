"""H162 standing mispricing scanner, daily job (kalshi-edge strategies/H162_ladder_mispricing_scanner/spec.md).
Research only: public Kalshi GETs (strikes/results), GitHub REST for this repo's release assets, never orders, no Kalshi
key, does not touch pilot/. For every recorder run at or after the first all-strike run (51554595787) whose recording
ended > 32 h ago (so its next-day 5pm events have settled), downloads its cryptoshort-l2 + ladder5pm-l2 assets, runs
sim/h162_scan.py (identical copy of kalshi-edge sim/l2_h162.py), draws the random-timing control, runs the control pass,
and writes OUT/runs/<run>/ (span.json, keys.csv, episodes.csv.gz, attempts.csv.gz, control.csv.gz) plus one summary
line per run to OUT/runs.jsonl (gap counts by check and magnitude, executable gaps, attempt P&L vs control per config).
Usage: python3 sim/h162_daily.py --out DIR [--max-runs 6] [--min-age-h 32]"""
import os, re, sys, json, gzip, glob, zlib, shutil, argparse, subprocess, datetime as dt, tempfile
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); SCAN = os.path.join(HERE, "h162_scan.py")
REPO = os.environ.get("GITHUB_REPOSITORY", "cheeseian/kalshi-recorder"); FIRST_RUN = 51554595787
BINS = [0, 0.01, 0.02, 0.05, 1e9]; BLAB = ["0-1c", "1-2c", "2-5c", ">5c"]


def gh_json(path): return json.loads(subprocess.check_output(["gh", "api", path]))


def assets():
    runs, page = {}, 1
    while True:
        rel = gh_json(f"repos/{REPO}/releases?per_page=100&page={page}")
        if not rel: break
        for r in rel:
            m = re.match(r"(cryptoshort|ladder5pm)-l2-\d{6}$", r["tag_name"])
            if not m: continue
            for a in r["assets"]:
                mm = re.search(r"_(\d{8}T\d{4})_(\d+)\.jsonl\.gz$", a["name"])
                if mm and int(mm.group(2)) >= FIRST_RUN and a["size"] > 1000:
                    runs.setdefault(int(mm.group(2)), {})[m.group(1)] = (a["id"], a["name"], mm.group(1))
        page += 1
    return runs


def control_draw(pre):
    att = pd.read_csv(pre + "_attempts.csv") if os.path.getsize(pre + "_attempts.csv") > 0 else pd.DataFrame()
    keys = pd.read_csv(pre + "_keys.csv").set_index("key"); span = json.load(open(pre + "_span.json")); rows = []
    for i, r in att.iterrows():
        k = len(json.loads(r["legs"])); first = keys.loc[r["key"], "first"]
        last = min(keys.loc[r["key"], "last"], span["last_ms"]) - (k + 1) * int(r["lat"])
        if last <= first: last = first + 1
        h = zlib.crc32(f"{int(r['lat'])}|{int(r['cap'])}|{r['key']}|{int(r['basket'])}|{int(r['t_ms'])}".encode()) / 2 ** 32
        rows.append(dict(id=i, lat=int(r["lat"]), cap=r["cap"], n=int(r["n"]), legs=r["legs"], u_ms=int(first + h * (last - first))))
    pd.DataFrame(rows, columns=["id", "lat", "cap", "n", "legs", "u_ms"]).to_csv(pre + "_controlin.csv", index=False)
    return len(rows)


def summarise(run, pre):
    span = json.load(open(pre + "_span.json")); hrs = (span["last_ms"] - span["first_ms"]) / 3.6e6
    e = pd.read_csv(pre + "_episodes.csv"); s = dict(run=run, first_ms=span["first_ms"], last_ms=span["last_ms"], hours=round(hrs, 3),
                                                     episodes=int(len(e)), executable=int((e.n_exec >= 1).sum()) if len(e) else 0)
    if len(e):
        e["bin"] = pd.cut(e.edge, BINS, labels=BLAB)
        s["census"] = {f"{t}|{b}": int(v) for (t, b), v in e.groupby(["typ", "bin"], observed=True).size().items()}
        s["executable_by_typ"] = {t: int(v) for t, v in e[e.n_exec >= 1].groupby("typ").size().items()}
    s["configs"] = {}
    if os.path.getsize(pre + "_attempts.csv") > 0:
        a = pd.read_csv(pre + "_attempts.csv"); a["row"] = range(len(a))
        c = pd.read_csv(pre + "_control.csv") if os.path.exists(pre + "_control.csv") and os.path.getsize(pre + "_control.csv") > 0 else pd.DataFrame(columns=["r", "pnl"])
        a = a.merge(c[["r", "pnl"]].rename(columns={"r": "row", "pnl": "ctl"}), on="row", how="left")
        for (L, C), g in a.groupby(["lat", "cap"]):
            s["configs"][f"L{int(L)}_C{int(C)}"] = dict(attempts=int(len(g)), pnl=round(float(g.pnl.sum()), 4), ctl_pnl=round(float(g.ctl.fillna(0).sum()), 4),
                                                        status=g.status.value_counts().to_dict(), unsettled=int((~g.settled.astype(bool)).sum()))
    return s


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--max-runs", type=int, default=6)
    ap.add_argument("--min-age-h", type=float, default=32); a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "runs"), exist_ok=True); idx = os.path.join(a.out, "runs.jsonl")
    done = {json.loads(l)["run"] for l in open(idx)} if os.path.exists(idx) else set()
    now = dt.datetime.now(dt.timezone.utc); todo = []
    for run, v in sorted(assets().items()):
        if run in done or "cryptoshort" not in v: continue
        end = dt.datetime.strptime(v["cryptoshort"][2], "%Y%m%dT%H%M").replace(tzinfo=dt.timezone.utc)
        if (now - end).total_seconds() / 3600 >= a.min_age_h: todo.append((run, v))
    print("runs to score", [r for r, _ in todo], flush=True)
    json.dump(dict(ts=now.isoformat(), scored_before=len(done), to_score=[r for r, _ in todo][:a.max_runs],
                   waiting=[r for r, _ in todo][a.max_runs:]), open(os.path.join(a.out, "last_scan.json"), "w"))
    meta = os.path.join(tempfile.gettempdir(), "h162_meta_cache.json")   # not committed: keeps the data branch small
    for run, v in todo[:a.max_runs]:
        tmp = tempfile.mkdtemp(prefix=f"h162_{run}_"); files = []
        for kind, (aid, name, _) in v.items():
            fn = os.path.join(tmp, name)
            with open(fn, "wb") as fh: subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream", f"repos/{REPO}/releases/assets/{aid}"], stdout=fh, check=True)
            files.append(fn)
        pre = os.path.join(tmp, str(run))
        subprocess.run([sys.executable, SCAN, "--out", pre, "--meta", meta] + files, check=True)
        if control_draw(pre): subprocess.run([sys.executable, SCAN, "--out", pre, "--meta", meta, "--control", pre + "_controlin.csv"] + files, check=True)
        else: open(pre + "_control.csv", "w").close()
        s = summarise(run, pre); d = os.path.join(a.out, "runs", str(run)); os.makedirs(d, exist_ok=True)
        for suf in ("span.json", "keys.csv"): shutil.copy(f"{pre}_{suf}", os.path.join(d, suf))
        for suf in ("episodes.csv", "attempts.csv", "control.csv"):
            with open(f"{pre}_{suf}", "rb") as fi, gzip.open(os.path.join(d, suf + ".gz"), "wb") as fo: shutil.copyfileobj(fi, fo)
        with open(idx, "a") as fh: fh.write(json.dumps(s, default=str) + "\n")
        print(json.dumps(s, default=str), flush=True)
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
