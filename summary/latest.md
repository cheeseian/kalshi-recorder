# Pilot daily summary 2026-12-30 (ET)

Updated 2026-12-31T02:01:47Z. Mode: **DRY**.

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
- At risk now: $4.94 of $5.00; open positions 0; live since None; duration over: None
- Today: 33 bids placed, 17 cancels
- Last quote 2026-12-31T02:00:00Z: universe 147, skipped {'shard': 0, 'days': 105, 'book': 3, 'mids': 0, 'conflict': 0}, eligible 39, candidates 44, kept 7, placed 9, not placed (cap) 28, at risk 4.94
  - KXBTCPRICE-60000-27JAN29 fair 0.21 (30.12 d) model 0.295: {'yes': 'below 10c', 'no': '0.54 (model 0.705) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN22 fair 0.1625 (23.12 d) model 0.2366: {'yes': 'below 10c', 'no': '0.58 (model 0.763) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN15 fair 0.09 (16.12 d) model 0.1609: {'yes': 'below 10c', 'no': '0.66 (model 0.839) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN08 fair 0.045 (9.12 d) model 0.0657: {'yes': 'below 10c', 'no': '0.70 (model 0.934) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB26 fair 0.3625 (58.12 d) model 0.436: {'yes': '0.11 (model 0.436) not placed: $5.00 cap', 'no': '0.38 (model 0.564) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB19 fair 0.3325 (51.12 d) model 0.4097: {'yes': 'below 10c', 'no': '0.41 (model 0.590) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB12 fair 0.285 (44.12 d) model 0.3786: {'yes': 'below 10c', 'no': '0.46 (model 0.621) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB05 fair 0.2675 (37.12 d) model 0.3412: {'yes': 'below 10c', 'no': '0.48 (model 0.659) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR14 fair 0.11 (74.08 d) model 0.0568: {'yes': 'below 10c', 'no': '0.64 (model 0.943) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR07 fair 0.075 (67.12 d) model 0.0444: {'yes': 'below 10c', 'no': '0.67 (model 0.956) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN31 fair 0.05 (32.12 d) model 0.0029: {'yes': 'below 10c', 'no': '0.70 (model 0.997) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN24 fair 0.045 (25.12 d) model 0.0007: {'yes': 'below 10c', 'no': '0.70 (model 0.999) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN17 fair 0.025 (18.12 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN10 fair 0.015 (11.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN03 fair 0.015 (4.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB28 fair 0.07 (60.12 d) model 0.0328: {'yes': 'below 10c', 'no': '0.68 (model 0.967) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB21 fair 0.085 (53.12 d) model 0.0225: {'yes': 'below 10c', 'no': '0.66 (model 0.978) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB14 fair 0.075 (46.12 d) model 0.0138: {'yes': 'below 10c', 'no': '0.67 (model 0.986) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB07 fair 0.065 (39.12 d) model 0.0072: {'yes': 'below 10c', 'no': '0.68 (model 0.993) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27MAY31 fair 0.515 (152.08 d) model 0.5852: {'yes': '0.26 (model 0.585)', 'no': '0.23 (model 0.415)'}
  - KXBTCPRICE-40000-27MAR31 fair 0.3875 (91.08 d) model 0.4585: {'yes': '0.13 (model 0.459)', 'no': '0.36 (model 0.541)'}
  - KXBTCPRICE-40000-27JUN30 fair 0.53 (182.08 d) model 0.6254: {'yes': '0.28 (model 0.625)', 'no': '0.22 (model 0.375)'}
  - KXBTCPRICE-40000-27JAN31 fair 0.185 (32.12 d) model 0.1847: {'yes': 'below 10c', 'no': '0.56 (model 0.815) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN10 fair 0.055 (11.12 d) model 0.0204: {'yes': 'below 10c', 'no': '0.69 (model 0.980) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN03 fair 0.015 (4.12 d) model 0.0001: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27FEB28 fair 0.295 (60.12 d) model 0.3473: {'yes': 'below 10c', 'no': '0.45 (model 0.653) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27APR30 fair 0.4475 (121.08 d) model 0.5309: {'yes': '0.19 (model 0.531)', 'no': '0.30 (model 0.469)'}
  - KXBTCPRICE-25000-27MAY31 fair 0.105 (152.08 d) model 0.0823: {'yes': 'below 10c', 'no': '0.64 (model 0.918)'}
  - KXBTCPRICE-25000-27MAR31 fair 0.085 (91.08 d) model 0.0205: {'yes': 'below 10c', 'no': '0.66 (model 0.980)'}
  - KXBTCPRICE-25000-27JUN30 fair 0.145 (182.08 d) model 0.1176: {'yes': 'below 10c', 'no': '0.60 (model 0.882)'}
  - KXBTCPRICE-25000-27JAN31 fair 0.025 (32.12 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27JAN10 fair 0.015 (11.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27FEB28 fair 0.06 (60.12 d) model 0.0037: {'yes': 'below 10c', 'no': '0.69 (model 0.996) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27APR30 fair 0.105 (121.08 d) model 0.0479: {'yes': 'below 10c', 'no': '0.64 (model 0.952)'}
  - KXBTCPRICE-130000-27MAY13 fair 0.035 (133.5 d) model 0.0047: {'yes': 'below 10c', 'no': '0.71 (model 0.995)'}
  - KXBTCPRICE-130000-27MAR18 fair 0.02 (77.5 d) model 0.0003: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-130000-27JUN10 fair 0.05 (161.5 d) model 0.0093: {'yes': 'below 10c', 'no': '0.70 (model 0.991)'}
  - KXBTCPRICE-130000-27JUL08 fair 0.065 (189.5 d) model 0.0153: {'yes': 'below 10c', 'no': '0.68 (model 0.985)'}
  - KXBTCPRICE-130000-27APR15 fair 0.035 (105.5 d) model 0.0016: {'yes': 'below 10c', 'no': '0.71 (model 0.998)'}
