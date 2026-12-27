# Daily paper check (2026-12-27 UTC; monitoring, not a trial)

Updated 2026-12-27T10:20:17Z. Spec: kalshi-edge strategies/paper_check/spec.md. Official verdicts: H146-prosp 2027-03-31, H149-prosp 2027-04-30, H161-prosp 2027-05-01.

## H149 far-OTM 5pm maker NO (frozen prospective rule, 10 ct)

- Expiries 4; orders placed 8 of 8 (drops {}); scored 8, awaiting settlement 0
- Print-through fills: **4 orders, 40.0 ct** (1-ct variant 4.0); fill-dates **3 / 60**; random-side control fills 40.0 ct
- Cancelled before the close 1; orders with q <= 0.97: 4
- At risk (max per day): $19.6 at 10 ct, $3.92 at the pilot's 2 ct
- L2 cross-check: {'final': 8, 'recorded': 8, 'share_recorded': 1.0, 'median_queue_ahead': 678.8850000000002, 'queue_fill_contracts': 50.0, 'sweeps_checked': 3, 'sweeps_confirmed': 3, 'print_fill_contracts_on_recorded': 40.0}
- H161 (W/H vs weekday, counts only): {'wh': {'orders': 6, 'scored': 6, 'fill_dates': 3, 'contracts': 40.0}, 'weekday': {'orders': 2, 'scored': 2, 'fill_dates': 0, 'contracts': 0}}; W/H fill-dates needed 20
- P&L: sealed until the official evaluation (H149-prosp / H161-prosp: no interim P&L looks)
- Kill: P&L-based kill rules sealed; fill-after-cancel cannot occur under the print-through rule (fills counted only before the cancel)
- Dry runner (pilot-data 2026-12-27.json): {'kill': None, 'at_risk': 0, 'cap': 3.96, 'filled_orders': 0, 'rules': {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}, 'live_start': None}

### H149 rule drift (spec vs dry runner)

| event | item | spec | dry runner | note |
|---|---|---|---|---|
| KXBTCD-26DEC2317 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXBTCD-26DEC2317 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2317 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXETHD-26DEC2317 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC2417 | quote_source | 1m candle at t: 0.02/0.03 | live orderbook: 0.02/0.03 | same prices |
| KXBTCD-26DEC2417 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2417 | quote_source | 1m candle at t: 0.02/0.03 | live orderbook: 0.02/0.03 | same prices |
| KXETHD-26DEC2417 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC2517 | quote_source | 1m candle at t: 0.02/0.03 | live orderbook: 0.02/0.03 | same prices |
| KXBTCD-26DEC2517 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2517 | quote_source | 1m candle at t: 0.0/0.01 | live orderbook: None/0.01 | prices differ |
| KXETHD-26DEC2517 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC2617 | quote_source | 1m candle at t: 0.02/0.03 | live orderbook: 0.02/0.03 | same prices |
| KXBTCD-26DEC2617 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2617 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXETHD-26DEC2617 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |

## H146 dump catcher

- Paper shadow (data-h146-shadow, updated 2026-12-27T09:50:37Z, L2 through 2026-12-27T08:30:09Z): fills 0, closed trips 0 / 40, realized $0, None c/ct (90% CI None), open 0, resting 13, max at risk $4.99, paper kill None, queue {'at_price_prints': 0, 'at_price_cleared': 0, 'through_prints': 0}
- L2 coverage by day: {'2026-12-23': 0.258, '2026-12-24': 0.864, '2026-12-25': 0.85, '2026-12-26': 0.867, '2026-12-27': 0.319}
- Dry runner: {'kill': None, 'at_risk': 4.785, 'cap': 5.0, 'fills': 0, 'rules': {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}, 'live_start': None}
- Eligible universe (public /markets, >= 3 d to close): shard 0 in the runner's series 73, other shards 74, spec-only series 0; last shard-0 market eligible until **2026-12-29T05:00:00Z**
- Runner's last quote: universe 150, eligible 21, skipped {'shard': 77, 'days': 0, 'book': 49, 'mids': 3, 'conflict': 0}

### H146 rule drift (prospective_spec vs dry runner, cumulative over hourly quotes)

| item | count |
|---|---|
| quotes | 105 |
| fair_mismatch | 0 |
| few_mids | 0 |
| spec_bids | 2676 |
| missing_cap | 1180 |
| missing_veto | 0 |
| missing_cross | 0 |
| missing_other | 0 |
| stale_price | 691 |
| extra | 0 |
| size_not_1 | 60 |
| inside_3d | 0 |
| max_bids_per_event | 8 |
| skipped_shard_max | 77 |
| skipped_book_max | 53 |
| not_placed_cap_max | 15 |
| late_quotes | 17 |
| missing_hours | 0 |
| veto_unavailable | 7 |
| worst_event | KXBTCY-27JAN0100 at 2026-12-25T11:00:00Z |

Examples:

- size_not_1: ['KXBTCMINY-27JAN01-40000.00 no @ 0.61 x 0.5', 'KXETHMINY-27JAN01-1250 no @ 0.62 x 0.5', 'KXBTCY-27JAN0100-B37500 no @ 0.69 x 0.5', 'KXBTCY-27JAN0100-B57500 no @ 0.7 x 0.5', 'KXBTCMINY-27JAN01-35000.00 no @ 0.71 x 0.5']
- late_quotes: ['2026-12-23T17:00:00Z quoted at 2026-12-23T17:35:43Z', '2026-12-23T17:00:00Z quoted at 2026-12-23T17:36:17Z', '2026-12-23T22:00:00Z quoted at 2026-12-23T22:10:37Z', '2026-12-24T03:00:00Z quoted at 2026-12-24T03:30:36Z', '2026-12-24T08:00:00Z quoted at 2026-12-24T08:50:33Z']
- missing_cap: ['KXBTCMINY-27JAN01-25000.00 no spec 0.73 (0.73 (model 1.000)) 2026-12-23T17:00:00Z', 'KXBTCMINY-27JAN01-30000.00 no spec 0.73 (0.73 (model 1.000)) 2026-12-23T17:00:00Z', 'KXETHMINY-27JAN01-1000 no spec 0.71 (0.71 (model 1.000)) 2026-12-23T17:00:00Z', 'KXBTCY-27JAN0100-T20000.00 no spec 0.74 (0.74 (model 1.000)) 2026-12-23T17:00:00Z', 'KXBTCY-27JAN0100-B87500 no spec 0.74 (0.74 (model 1.000)) 2026-12-23T17:00:00Z']
- stale_price: ['KXETHMINY-27JAN01-1250 no spec 0.64 resting 0.62 2026-12-23T18:00:00Z', 'KXBTCY-27JAN0100-B52500 no spec 0.56 resting 0.55 2026-12-23T18:00:00Z', 'KXBTCY-27JAN0100-B42500 no spec 0.49 resting 0.50 2026-12-23T18:00:00Z', 'KXETHY-27JAN0100-B1875 no spec 0.70 resting 0.69 2026-12-23T18:00:00Z', 'KXETHY-27JAN0100-B1375 yes spec 0.15 resting 0.14 2026-12-23T18:00:00Z']
