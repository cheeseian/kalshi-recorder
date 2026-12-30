# Pilot daily summary 2026-12-30 (ET)

Updated 2026-12-30T22:10:27Z. Mode: **DRY**.

## H149 far-OTM 5pm maker NO

- Kill: not triggered; rules {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}
- Realized P&L (cumulative): $+0.00; losing fills 0/3; filled orders 0/40
- At risk now: $0.00 of $3.96; live since None; duration over: None
- KXBTCD-26DEC3017: S0 48415.24 sd 0.010709 target 49199.22 K 49249.99 (KXBTCD-26DEC3017-T49249.99) yes bid/ask 0.03/0.04 q 0.96 size 2.0 cancel level 48832.61 -> place 
- KXETHD-26DEC3017: S0 1558.37 sd 0.01151 target 1585.51 K 1589.99 (KXETHD-26DEC3017-T1589.99) yes bid/ask 0.04/0.05 q 0.95 size 2.0 cancel level 1574.18 -> place 
- level hit KXBTCD-26DEC3017: high 48880.0 >= 48832.61 at 2026-12-30T21:30:37Z
- level hit KXETHD-26DEC3017: high 1575.3 >= 1574.18 at 2026-12-30T21:35:14Z
- SETTLED KXETHD-26DEC3017-T1589.99: no, P&L +0.00, cumulative +0.00
- SETTLED KXBTCD-26DEC3017-T49249.99: no, P&L +0.00, cumulative +0.00

## H146 dump catcher

- Kill: not triggered; rules {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}
- Realized P&L (cumulative): $+0.00; worst event (None, 0.0); fills 0/40; mean/ct None; print-throughs filled 0/0
- At risk now: $4.93 of $5.00; open positions 0; live since None; duration over: None
- Today: 16 bids placed, 0 cancels
- Last quote 2026-12-30T22:00:00Z: universe 147, skipped {'shard': 0, 'days': 105, 'book': 3, 'mids': 0, 'conflict': 0}, eligible 39, candidates 44, kept 0, placed 16, not placed (cap) 28, at risk 4.935
  - KXBTCPRICE-60000-27JAN29 fair 0.175 (30.28 d) model 0.2245: {'yes': 'below 10c', 'no': '0.57 (model 0.775) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN22 fair 0.13 (23.28 d) model 0.1701: {'yes': 'below 10c', 'no': '0.62 (model 0.830) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN15 fair 0.085 (16.28 d) model 0.1045: {'yes': 'below 10c', 'no': '0.66 (model 0.895) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN08 fair 0.045 (9.28 d) model 0.0336: {'yes': 'below 10c', 'no': '0.70 (model 0.966) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB26 fair 0.33 (58.28 d) model 0.3659: {'yes': 'below 10c', 'no': '0.42 (model 0.634) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB19 fair 0.295 (51.28 d) model 0.3386: {'yes': 'below 10c', 'no': '0.45 (model 0.661) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB12 fair 0.255 (44.28 d) model 0.3069: {'yes': 'below 10c', 'no': '0.49 (model 0.693) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB05 fair 0.22 (37.28 d) model 0.2694: {'yes': 'below 10c', 'no': '0.53 (model 0.731) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR14 fair 0.115 (74.24 d) model 0.0869: {'yes': 'below 10c', 'no': '0.63 (model 0.913) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR07 fair 0.0775 (67.28 d) model 0.0707: {'yes': 'below 10c', 'no': '0.67 (model 0.929) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN31 fair 0.055 (32.28 d) model 0.0073: {'yes': 'below 10c', 'no': '0.69 (model 0.993) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN24 fair 0.045 (25.28 d) model 0.0023: {'yes': 'below 10c', 'no': '0.70 (model 0.998) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN17 fair 0.025 (18.28 d) model 0.0003: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN10 fair 0.015 (11.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN03 fair 0.015 (4.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB28 fair 0.075 (60.28 d) model 0.0549: {'yes': 'below 10c', 'no': '0.67 (model 0.945) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB21 fair 0.085 (53.28 d) model 0.0401: {'yes': 'below 10c', 'no': '0.66 (model 0.960) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB14 fair 0.075 (46.28 d) model 0.0267: {'yes': 'below 10c', 'no': '0.67 (model 0.973) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB07 fair 0.065 (39.28 d) model 0.0156: {'yes': 'below 10c', 'no': '0.68 (model 0.984) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27MAY31 fair 0.54 (152.24 d) model 0.6559: {'yes': '0.29 (model 0.656)', 'no': '0.21 (model 0.344)'}
  - KXBTCPRICE-40000-27MAR31 fair 0.445 (91.24 d) model 0.5438: {'yes': '0.19 (model 0.544)', 'no': '0.30 (model 0.456)'}
  - KXBTCPRICE-40000-27JUN30 fair 0.565 (182.24 d) model 0.6907: {'yes': '0.31 (model 0.691)', 'no': '0.18 (model 0.309)'}
  - KXBTCPRICE-40000-27JAN31 fair 0.205 (32.28 d) model 0.2753: {'yes': 'below 10c', 'no': '0.54 (model 0.725) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN10 fair 0.065 (11.28 d) model 0.0567: {'yes': 'below 10c', 'no': '0.68 (model 0.943) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN03 fair 0.025 (4.28 d) model 0.0017: {'yes': 'below 10c', 'no': '0.72 (model 0.998) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27FEB28 fair 0.35 (60.28 d) model 0.4405: {'yes': '0.10 (model 0.441) not placed: $5.00 cap', 'no': '0.40 (model 0.559) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27APR30 fair 0.495 (121.24 d) model 0.6084: {'yes': '0.24 (model 0.608)', 'no': '0.25 (model 0.392)'}
  - KXBTCPRICE-25000-27MAY31 fair 0.105 (152.24 d) model 0.1126: {'yes': 'below 10c', 'no': '0.64 (model 0.887)'}
  - KXBTCPRICE-25000-27MAR31 fair 0.085 (91.24 d) model 0.0339: {'yes': 'below 10c', 'no': '0.66 (model 0.966)'}
  - KXBTCPRICE-25000-27JUN30 fair 0.145 (182.24 d) model 0.1535: {'yes': 'below 10c', 'no': '0.60 (model 0.846)'}
  - KXBTCPRICE-25000-27JAN31 fair 0.025 (32.28 d) model 0.0002: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27JAN10 fair 0.015 (11.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27FEB28 fair 0.06 (60.28 d) model 0.0078: {'yes': 'below 10c', 'no': '0.69 (model 0.992) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27APR30 fair 0.105 (121.24 d) model 0.0705: {'yes': 'below 10c', 'no': '0.64 (model 0.930)'}
  - KXBTCPRICE-130000-27MAY13 fair 0.035 (133.66 d) model 0.0045: {'yes': 'below 10c', 'no': '0.71 (model 0.995)'}
  - KXBTCPRICE-130000-27MAR18 fair 0.02 (77.66 d) model 0.0003: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-130000-27JUN10 fair 0.055 (161.66 d) model 0.009: {'yes': 'below 10c', 'no': '0.69 (model 0.991)'}
  - KXBTCPRICE-130000-27JUL08 fair 0.065 (189.66 d) model 0.0149: {'yes': 'below 10c', 'no': '0.68 (model 0.985)'}
  - KXBTCPRICE-130000-27APR15 fair 0.035 (105.66 d) model 0.0016: {'yes': 'below 10c', 'no': '0.71 (model 0.998)'}
