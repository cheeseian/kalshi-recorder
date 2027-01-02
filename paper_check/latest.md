# Daily paper check (2027-01-02 UTC; monitoring, not a trial)

Updated 2027-01-02T10:13:32Z. Spec: kalshi-edge strategies/paper_check/spec.md. Official verdicts: H146-prosp 2027-03-31, H149-prosp 2027-04-30, H161-prosp 2027-05-01.

## H149 far-OTM 5pm maker NO (frozen prospective rule, 10 ct)

- Expiries 10; orders placed 20 of 20 (drops {}); scored 20, awaiting settlement 0
- Print-through fills: **6 orders, 60.0 ct** (1-ct variant 6.0); fill-dates **5 / 60**; random-side control fills 80.0 ct
- Cancelled before the close 4; orders with q <= 0.97: 11
- At risk (max per day): $19.6 at 10 ct, $3.92 at the pilot's 2 ct
- L2 cross-check: {'final': 20, 'recorded': 20, 'share_recorded': 1.0, 'median_queue_ahead': 1953.29, 'queue_fill_contracts': 70.0, 'sweeps_checked': 5, 'sweeps_confirmed': 5, 'print_fill_contracts_on_recorded': 60.0}
- H161 (W/H vs weekday, counts only): {'wh': {'orders': 18, 'scored': 18, 'fill_dates': 5, 'contracts': 60.0}, 'weekday': {'orders': 2, 'scored': 2, 'fill_dates': 0, 'contracts': 0}}; W/H fill-dates needed 20
- P&L: sealed until the official evaluation (H149-prosp / H161-prosp: no interim P&L looks)
- Kill: P&L-based kill rules sealed; fill-after-cancel cannot occur under the print-through rule (fills counted only before the cancel)
- Dry runner (pilot-data 2027-01-02.json): {'kill': None, 'at_risk': 0, 'cap': 3.96, 'filled_orders': 0, 'rules': {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}, 'live_start': None}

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
| KXBTCD-26DEC2717 | quote_source | 1m candle at t: 0.06/0.07 | live orderbook: 0.06/0.07 | same prices |
| KXBTCD-26DEC2717 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2717 | quote_source | 1m candle at t: 0.0/0.01 | live orderbook: None/0.01 | prices differ |
| KXETHD-26DEC2717 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC2817 | quote_source | 1m candle at t: 0.03/0.04 | live orderbook: 0.03/0.04 | same prices |
| KXBTCD-26DEC2817 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2817 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXETHD-26DEC2817 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC2917 | quote_source | 1m candle at t: 0.03/0.04 | live orderbook: 0.03/0.04 | same prices |
| KXBTCD-26DEC2917 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC2917 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXETHD-26DEC2917 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC3017 | quote_source | 1m candle at t: 0.03/0.04 | live orderbook: 0.03/0.04 | same prices |
| KXBTCD-26DEC3017 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC3017 | quote_source | 1m candle at t: 0.04/0.05 | live orderbook: 0.04/0.05 | same prices |
| KXETHD-26DEC3017 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-26DEC3117 | quote_source | 1m candle at t: 0.02/0.03 | live orderbook: 0.02/0.03 | same prices |
| KXBTCD-26DEC3117 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-26DEC3117 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXETHD-26DEC3117 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXBTCD-27JAN0117 | quote_source | 1m candle at t: 0.03/0.04 | live orderbook: 0.03/0.04 | same prices |
| KXBTCD-27JAN0117 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |
| KXETHD-27JAN0117 | quote_source | 1m candle at t: 0.01/0.02 | live orderbook: 0.01/0.02 | same prices |
| KXETHD-27JAN0117 | size_known | 10.0 | 2.0 | pilot_proposal.md: 2 contracts; the prospective spec scores 10 |

## H146 dump catcher

- Paper shadow (data-h146-shadow, updated 2027-01-01T09:40:26Z, L2 through 2027-01-01T05:00:36Z): fills 0, closed trips 0 / 40, realized $0, None c/ct (90% CI None), open 0, resting 16, max at risk $5.0, paper kill None, queue {'at_price_prints': 0, 'at_price_cleared': 0, 'through_prints': 0}
- L2 coverage by day: {'2026-12-23': 0.258, '2026-12-24': 0.864, '2026-12-25': 0.85, '2026-12-26': 0.867, '2026-12-27': 0.866, '2026-12-28': 0.801, '2026-12-29': 0.829, '2026-12-30': 0.844, '2026-12-31': 0.844, '2027-01-01': 0.18}
- Dry runner: {'kill': None, 'at_risk': 4.995, 'cap': 5.0, 'fills': 0, 'rules': {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}, 'live_start': None}
- Eligible universe (public /markets, >= 3 d to close, runner's series): by shard {'2': 109}; on the paper shards [0, 2] 109 (shard 0 0, other shards 109), spec-only series 0; last paper-shard market eligible until **2027-12-29T04:59:59Z** (shard 0: None)
- Runner's last quote: universe 112, eligible 102 (by shard {'2': 102}), skipped {'shard': 0, 'days': 3, 'book': 6, 'mids': 1, 'conflict': 0}

### H146 rule drift (prospective_spec vs dry runner, cumulative over hourly quotes)

| item | count |
|---|---|
| quotes | 264 |
| fair_mismatch | 0 |
| few_mids | 0 |
| spec_bids | 8492 |
| missing_cross | 0 |
| missing_other | 0 |
| stale_price | 691 |
| extra | 0 |
| size_not_1 | 0 |
| inside_3d | 0 |
| max_bids_per_event | 11 |
| skipped_shard_max | 77 |
| skipped_book_max | 55 |
| not_placed_cap_max | 101 |
| late_quotes | 32 |
| duplicate_quotes | 30 |
| missing_hours | 0 |
| veto_unavailable | 23 |
| worst_event | KXBTCMAXY-BTC-27DEC31 at 2027-01-02T03:00:00Z |

Hourly quotes by UTC day (late = > 10 min after the hour; duplicate = hour already quoted; the hand-over fix of 2026-12-31 should take both to 0):

| day | quotes | late | duplicate |
|---|---|---|---|
| 2026-12-24 | 27 | 4 | 3 |
| 2026-12-25 | 28 | 4 | 4 |
| 2026-12-26 | 28 | 4 | 4 |
| 2026-12-27 | 28 | 4 | 4 |
| 2026-12-28 | 28 | 4 | 4 |
| 2026-12-29 | 28 | 4 | 4 |
| 2026-12-30 | 28 | 4 | 4 |
| 2026-12-31 | 25 | 1 | 1 |
| 2027-01-01 | 24 | 0 | 0 |
| 2027-01-02 | 11 | 0 | 0 |

### H146 approved deviations (owner-approved pilot proposal; reported, not drift)

| item | count |
|---|---|
| approved_veto | 11 |
| approved_cap | 5163 |
| approved_cap_per_hour_mean | 19.56 |
| approved_cap_per_hour_max | 101 |
| approved_half_size | 124 |
| approved_quote_gap_rows | 3921 |
| approved_quote_gap_differ | 462 |
| approved_quote_gap_mean_c | 0.086 |
| approved_quote_gap_max_c | 3.5 |
| approved_quote_gap_bid_changes | 54 |
- approved_veto: DVOL veto (pilot_proposal.md Rule: skip a bid when the model puts the side's fair below bid + 5c)
- approved_cap: $5 at-risk cap (pilot_proposal.md Size; spec bids left out because the cap was full)
- approved_half_size: 0.5 contract when the price is > 60c (pilot_proposal.md Size: 'fractional (0.5) when the price is > 60c')
- approved_quote_gap: hour-H mid from the live book, not the recorded L2 book (inherent to live trading; measured against the hour-H candle mid the runner logs since 2026-12-28)

Examples:

- late_quotes: ['2026-12-23T17:00:00Z quoted at 2026-12-23T17:35:43Z', '2026-12-23T17:00:00Z quoted at 2026-12-23T17:36:17Z', '2026-12-23T22:00:00Z quoted at 2026-12-23T22:10:37Z', '2026-12-24T03:00:00Z quoted at 2026-12-24T03:30:36Z', '2026-12-24T08:00:00Z quoted at 2026-12-24T08:50:33Z']
- approved_cap: ['KXBTCMINY-27JAN01-25000.00 no spec 0.73 (0.73 (model 1.000)) 2026-12-23T17:00:00Z', 'KXBTCMINY-27JAN01-30000.00 no spec 0.73 (0.73 (model 1.000)) 2026-12-23T17:00:00Z', 'KXETHMINY-27JAN01-1000 no spec 0.71 (0.71 (model 1.000)) 2026-12-23T17:00:00Z', 'KXBTCY-27JAN0100-T20000.00 no spec 0.74 (0.74 (model 1.000)) 2026-12-23T17:00:00Z', 'KXBTCY-27JAN0100-B87500 no spec 0.74 (0.74 (model 1.000)) 2026-12-23T17:00:00Z']
- duplicate_quotes: ['2026-12-23T17:00:00Z quoted again at 2026-12-23T17:36:17Z', '2026-12-23T22:00:00Z quoted again at 2026-12-23T22:10:37Z', '2026-12-24T03:00:00Z quoted again at 2026-12-24T03:30:36Z', '2026-12-24T08:00:00Z quoted again at 2026-12-24T08:50:33Z', '2026-12-24T17:00:00Z quoted again at 2026-12-24T17:30:46Z']
- stale_price: ['KXETHMINY-27JAN01-1250 no spec 0.64 resting 0.62 2026-12-23T18:00:00Z', 'KXBTCY-27JAN0100-B52500 no spec 0.56 resting 0.55 2026-12-23T18:00:00Z', 'KXBTCY-27JAN0100-B42500 no spec 0.49 resting 0.50 2026-12-23T18:00:00Z', 'KXETHY-27JAN0100-B1875 no spec 0.70 resting 0.69 2026-12-23T18:00:00Z', 'KXETHY-27JAN0100-B1375 yes spec 0.15 resting 0.14 2026-12-23T18:00:00Z']
- approved_quote_gap: ["KXETHMINY-27JAN01-1250 2026-12-28T17:00:00Z live mid 0.04 candle mid 0.045: bids {'yes': None, 'no': 0.71} vs {'yes': None, 'no': 0.7}", "KXBTCPRICE-60000-27JAN15 2026-12-31T07:00:00Z live mid 0.185 candle mid 0.18: bids {'yes': None, 'no': 0.56} vs {'yes': None, 'no': 0.57}", "KXBTCPRICE-60000-27FEB19 2026-12-31T07:00:00Z live mid 0.445 candle mid 0.45: bids {'yes': 0.18, 'no': 0.31} vs {'yes': 0.19, 'no': 0.31}", "KXBTCPRICE-60000-27FEB12 2026-12-31T08:00:00Z live mid 0.395 candle mid 0.4: bids {'yes': 0.14, 'no': 0.35} vs {'yes': 0.15, 'no': 0.35}", "KXBTCPRICE-30000-27MAR07 2026-12-31T08:00:00Z live mid 0.075 candle mid 0.07: bids {'yes': None, 'no': 0.67} vs {'yes': None, 'no': 0.68}"]
- approved_veto: ['KXBTCMINY-BTC-27DEC31-3000000 no spec 0.42 (0.42 vetoed (model 0.457 < bid + 5c)) 2027-01-01T22:00:00Z', 'KXBTCMINY-BTC-27DEC31-3250000 no spec 0.32 (0.32 vetoed (model 0.362 < bid + 5c)) 2027-01-01T23:00:00Z', 'KXBTCMINY-BTC-27DEC31-3000000 no spec 0.42 (0.42 vetoed (model 0.439 < bid + 5c)) 2027-01-01T23:00:00Z', 'KXBTCMINY-BTC-27DEC31-2750000 no spec 0.47 (0.47 vetoed (model 0.519 < bid + 5c)) 2027-01-01T23:00:00Z', 'KXBTCMINY-BTC-27DEC31-3000000 no spec 0.40 (0.40 vetoed (model 0.436 < bid + 5c)) 2027-01-02T00:00:00Z']
