# Live micro pilots: H149 and H146

Approved by the owner on 2026-12-23. Rules: kalshi-edge `strategies/H149_far_otm_5pm_maker/pilot_proposal.md` and
`strategies/H146_dump_catcher/pilot_proposal.md`. Runtime: `.github/workflows/pilot.yml`. Logs: the `pilot-data` branch.

## Modes and switches
- **Dry run (default).** The pilot computes and logs every decision and intended order, and sends nothing to Kalshi.
- **Live** only when both of these hold:
  - the repo secrets `KALSHI_PILOT_KEY_ID` and `KALSHI_PILOT_PRIVATE_KEY` are set (a dedicated Kalshi API key with
    trading permission, never the recorder's read-only key);
  - the file `pilot/LIVE` exists on `main`.
- **Stop.** Either of these cancels every `h149-` / `h146-` order and stops the chain:
  - commit `pilot/STOP` to `main` (re-read from origin every 2 min);
  - set the repo variable `PILOT_STOP=1` (read at the start of each run).
  - Deleting `pilot/LIVE` mid-run stops new orders; cancels keep running.
- The pilot never cancels, sells or counts any order or position without its own prefix (`kbot-` orders belong to the
  live trader). H146 also skips markets where the account has a non-pilot position or resting order, because Kalshi
  nets YES/NO positions per market.

## Caps and kill rules (checked before every order / after every fill and settlement)
| | H149 | H146 |
|---|---|---|
| $ at risk (open bids + cost of open positions) | <= $3.96 | <= $5.00 |
| kill | realized <= -$3.00; 3 losing fills; any fill after the cancel level was seen | realized <= -$2.50; one event < -$1.50; mean < -5c/ct after 15 fills; < 30% of strict print-throughs filled us (from 5 print-throughs on) |
| on kill | cancel all H149 orders; fills settle | cancel H146 entry bids; exits keep unwinding positions |
| duration | 3 weeks from the first live order or 40 filled orders | 3 weeks or 40 entry fills |
| shard | market's shard (2 for KXBTCD/KXETHD); size cut to shard cash | shards 0 and 2 since 2026-12-30, when shard 0 emptied (pilot.yml env `PILOT_H146_SHARDS: "0,2"`; code default "0"; `h146.ALLOWED_SHARDS`; free cash checked per shard) |

## Implementation notes
- **H149 timing.** The decision is made at 13:00 ET, with a 5 min grace; a run that starts later skips the day.
- **H149 spot.** Spot comes from Binance klines on `data-api.binance.vision`, because `api.binance.com` returns 451
  to US runners. The cancel check polls the in-progress 1m bar every 10 s.
- **Chain boundaries.** Runs end at 03:30, 08:30, 12:30, 17:10 and 22:30 ET, so no runner hand-over falls inside the
  13:00-17:00 window, and every hand-over falls mid-hour (03:50 and 08:00 until 2026-12-31).
- **H146 hand-over.** Each hour is quoted once: a new run restores the last quoted hour from the `h146_quote` events
  in pilot-data and next quotes at the following H + 1 min. Until 2026-12-31 every new run re-quoted the hour the old
  run had already quoted (e.g. 03:00 UTC quoted at 03:01 and again at 03:30), which paper_check counted as late
  quotes (21 by 2026-12-31, all duplicates; no hour was ever missed). A run that starts inside an hour nobody quoted
  (old run died) quotes it at once.
- **H146 fair.** Fair is the median of the as-of hourly candle mids at H-5h..H-1h plus the live book at H. A mid is
  valid when the spread is <= 30c, and the median needs at least 3 valid mids.
- **H146 bids.**
  - Series: the 14 of prospective_spec.md (KXBTCMAX100, KXBTCMAX150 and KXBTCMAXW added 2026-12-25).
  - Every whole hour each resting bid is re-priced to that hour's fair (prospective_spec.md): it is kept, with its
    queue place, only when the new price and size are identical; otherwise it is cancelled and re-placed.
  - Both sides of every eligible market are quoted, several markets of one event included; once a market of an event
    holds a position, every bid in the event is cancelled and none goes up until the position is closed.
  - Candidates are taken longest-dated first, then cheaper, while the $5 cap allows (`h146.cap_key`); each bid the
    cap leaves out is noted "not placed: $5.00 cap" in its quote row.
  - The DVOL veto uses Deribit and Binance. If they fail, the veto is skipped and that is logged.

## H146: deviations from prospective_spec.md (decided 2026-12-28)
The dry runner follows prospective_spec.md except where the pilot proposal the owner approved on 2026-12-23 ("H146:
your proposed pilot, at most $5 at risk"; kalshi-edge `strategies/H146_dump_catcher/pilot_proposal.md`) says otherwise,
plus one deviation that live trading cannot avoid. `sim/paper_check.py` reports these under `approved_*` keys in a
separate table and no longer counts them as drift (before 2026-12-28 they were `size_not_1`, `missing_veto`,
`missing_cap`).

| item | spec | runner | why |
|---|---|---|---|
| size | 1 contract | 1, or 0.5 when the price is > 60c | proposal, Size: "1 contract per fill, or fractional (0.5) when the price is > 60c". In the dry log (Dec 25 20:00 - Dec 28 05:00 UTC, 68 quotes) ~17 of ~22 spec bids per hour are above 60c; at 0.5 about 13.6 bids fit under $5, at 1 contract only ~9.5. |
| DVOL veto | none ("No model veto ... optional there") | on: skip a side when the model fair < bid + 5c | proposal, Rule: the models "serve only as a veto ... skip a bid when the model puts the side's fair below the bid price + 5c". Kept on (a safety control in the approved rule); it has not vetoed a single bid in the dry log so far. |
| $5 cap | none (paper, every bid) | $5 at risk (bids + positions), `core.CAP` | proposal, Size: "Max $5 at risk across all open bids and positions". Not raised. The spec defines no priority among bids (it has no cap), so the runner's order stays: longest-dated first, then cheaper. Dry log: ~8.8 spec bids per hour fall outside the cap (7-11; ~12.8 if size were 1). |
| hour-H mid | recorded L2 book at H (candle fallback) | live `/markets` book at H + 1 min | inherent to live trading; the runner never downloads L2. Each quote row also logs `candle_mid_h` (the hour-H candle's mid, when that candle is out) and `fair_candle` (the fair it would give); the paper check reports the gap (`approved_quote_gap_*`), and the shadow measures it against L2. |
- **Restart safety.** On start the runner rebuilds orders from the `pilot-data` log, refreshed from Kalshi. It then:
  - finds an order whose create call errored by its `client_order_id` (an `intent` with no matching `place`);
  - cancels pilot-prefixed resting orders the log does not know;
  - reloads fills of our order ids since 2026-12-23, so P&L uses only the pilot's own fills;
  - restores kill states, H149 decisions and print-through counts from the log.
- Tests: `python -m pytest -q pilot/tests` (mocked Kalshi and Binance).
