# Kalshi 15-minute order-book recorder

Read-only research tool. Every 5 hours a GitHub Actions job records Kalshi's websocket order books for the 15-minute
series (full windows, last 2 minutes kept separately), runs queue-aware maker and arbitrage simulations on them, and
commits small result CSVs to the `data` branch. It never places orders.

Setup: add repository secrets `KALSHI_API_KEY_ID` and `KALSHI_PRIVATE_KEY` (PEM text). Use a dedicated Kalshi API key
for this so it can be revoked independently. Then run the `record` workflow once from the Actions tab.

Files: `ws_book.py` (collector), `kalshi_client.py` (request signing), `series_watch.py` (older authenticated 15M listing / reward check; superseded by listing_watch.py and lip_watch.py),
`sim/` (H7b late favorite maker, H7c two-sided maker, H36 ladder arbitrage, H54 Coin Race basket, H8a equity open,
ladder snapshots).

`rt_watch.py` / `rt.yml`: Rotten Tomatoes snapshots for open KXRT ladders every 30 min (`rt-data` branch).
`kworb_watch.py` / `kworb.yml`: kworb.net Spotify US/Global daily + weekly charts every 3 h (full rows only when a chart
changes; every run logs when each chart was first seen) plus the open Luminate album / Billboard / artist-streams ladders
(`kworb-data` branch, 90-day artifacts). kworb keeps only ~30 days of daily history, so this is the only durable copy.

`listing_watch.py` / `listing.yml`: new-listing watcher (H14/H150), hourly via ticker.yml (cron backup). Diffs public
GET /series against `watch-data:listings/series_state.json.gz`, probes fast series (15M, hourly, daily crypto) for first
markets or re-listings, logs every event with its category/frequency/pattern flags and the frozen rule that would apply
to `watch-data:listings/new_listings.jsonl` (run summaries in `runs.jsonl`). New crypto series, and fast financial /
commodity series, with <= 200 open markets are appended to `extra_series.txt` as `!SERIES  # auto <date> ...` (max 6 per
run, 40 live); `slim_raw.py` keeps their windows in full for 60 days and `record.yml` copies them to monthly
`newlist-l2-YYYYMM` release assets. Put `# noauto SERIES` in extra_series.txt to stop a series being (re-)added.
`lip_watch.py` / `lip.yml`: liquidity-incentive watcher (H28 data), hourly. Public GET /incentive_programs (active +
upcoming) to `watch-data:lip/`: program registry (`programs/YYYY-MM.jsonl`), hourly counts and appear/vanish diffs
(`hourly.jsonl`), programs on fast books (`fast/`) and thin ladders (`thin/`) with top of book, daily totals (`daily/`).
Both use only the public API (`pub_api.py`), no key, never orders.

H164 (kalshi-edge `strategies/H164_lip_resting_quotes/spec.md`): six long-dated LIP series (KXDPRESPRIMARY, KXRPRESPRIMARY,
KXPRESSTATEPERSON, KXGRAMMY, KXLINEUP, KXCPIYOY) are recorded in full via extra_series.txt + slim_raw.py and kept as monthly
`lip-l2-YYYYMM` release assets (prospective test to 2027-01-24, evaluation 2027-01-26). KXRT and the other recorded LIP
markets stay in their own assets.

`sim/h146_shadow.py` / `h146_shadow.yml`: H146 paper shadow (monitoring, not a trial; spec kalshi-edge
`strategies/H146_dump_catcher/shadow/spec.md`), daily. Replays every dry H146 decision in `pilot-data` (read only)
against the new `cryptolong-l2-*` assets with queue-aware fills (back of the displayed queue, only prints at our price
eat the queue, through-prints fill up to their size, maker fee), keeps the pilot's blocks, $5 cap, exit rule and paper
kill rules itself, settles from public /markets, and appends to `data-h146-shadow:h146_shadow/` (`events.jsonl`,
`runs.jsonl`, `latest.md`, `summary.json`, `state.json` for the incremental resume). Never touches `pilot/`, no key,
never orders. Local run: `python3 sim/h146_shadow.py --events <pilot-data>/events --l2 <dir> --out <dir> [--fetch]`;
tests: `python3 -m pytest -q sim/test_h146_shadow.py`.

`sim/paper_check.py` / `paper_check.yml`: daily paper check of the H149 / H161 / H146 forward tests (monitoring, not a
trial; spec kalshi-edge `strategies/paper_check/spec.md`). Re-derives the frozen H149-prosp rule per 5pm expiry from
public data (Binance 1m klines on data-api.binance.vision, public /markets, 1m candles, /markets/trades), counts
print-through fills, runs the L2 queue cross-check on `ladder5pm-l2-*` (`cryptoshort-l2-*` fallback), tags H161 W/H days,
summarizes the H146 shadow, lists every drift of the dry runner (`pilot-data`, read only) from the specs, and appends to
`data-paper-check:paper_check/` (`latest.md`, `daily.jsonl`, `h149_orders.json`, `drift.json`, `state.json`). H149/H161
P&L and settlement results are sealed (never written) until their official evaluations. Never touches `pilot/`, no key,
never orders. `h146_shadow.yml` and `paper_check.yml` are also dispatched once a day by `ticker.yml` (crons as backup).
Tests: `python3 -m pytest -q sim/test_paper_check.py`.

BTC/ETH in full (since 2026-12-24): `ws_book.family_markets` discovers every `KXBTC*`/`KXETH*` series from GET /series
(every 30 min) and subscribes every open market of each, all strikes, whole life: hourly/daily KXBTCD/KXETHD/KXBTC/KXETH
ladders (hourly listings pre-subscribed before the top of the hour), hourly max/min, daily thresholds, economic-event
and one-off series (hourly/daily series listed every minute, others every 15 min). `slim_raw.py` keeps every
KXBTC*/KXETH* message in full, KXBTC15M/KXETH15M every window. Monthly release assets: `crypto15m-l2-YYYYMM` (15M windows)
and `cryptoshort-l2-YYYYMM` (every other BTC/ETH ticker not in `cryptolong-l2` or `ladder5pm-l2`; the 5pm KXBTCD/KXETHD
events go to `ladder5pm-l2`, now every strike from the listing ~25 h out). Estimated +4-5M messages/hour on the slimmed
stream (~1.4 GB 30-day artifact per run), crypto15m ~0.6 GB and cryptoshort ~0.2-0.3 GB per run.

`sim/h162_daily.py` / `h162.yml`: H162 standing mispricing scanner (research only; spec kalshi-edge
`strategies/H162_ladder_mispricing_scanner/spec.md`), daily. For every run since the first all-strike run (51554595787)
whose recording ended > 32 h ago, downloads its `cryptoshort-l2` + `ladder5pm-l2` assets and runs `sim/h162_scan.py`
(byte-identical copy of kalshi-edge `sim/l2_h162.py`): model-free no-arbitrage census on KXBTCD/KXETHD/KXBTC/KXETH
(threshold monotonicity, range sums, range-vs-threshold partitions), sequential 250/500 ms taker attempts at $40/$100
with unwind, and a random-timing control; appends to `data-h162:h162/` (`runs.jsonl` one summary per run,
`runs/<run>/` episodes/attempts/control). Public Kalshi GETs only, no key, never orders, does not touch `pilot/`.
