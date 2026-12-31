# Pilot daily summary 2026-12-30 (ET)

Updated 2026-12-31T01:11:28Z. Mode: **DRY**.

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
- Today: 24 bids placed, 8 cancels
- Last quote 2026-12-31T01:00:00Z: universe 147, skipped {'shard': 0, 'days': 105, 'book': 3, 'mids': 0, 'conflict': 0}, eligible 39, candidates 43, kept 8, placed 8, not placed (cap) 27, at risk 4.935
  - KXBTCPRICE-60000-27JAN29 fair 0.1875 (30.17 d) model 0.3492: {'yes': 'below 10c', 'no': '0.56 (model 0.651) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN22 fair 0.14 (23.17 d) model 0.2905: {'yes': 'below 10c', 'no': '0.61 (model 0.709) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN15 fair 0.085 (16.17 d) model 0.2111: {'yes': 'below 10c', 'no': '0.66 (model 0.789) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN08 fair 0.045 (9.17 d) model 0.1014: {'yes': 'below 10c', 'no': '0.70 (model 0.899) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB26 fair 0.345 (58.17 d) model 0.4852: {'yes': 'below 10c', 'no': '0.40 (model 0.515) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB19 fair 0.315 (51.17 d) model 0.4603: {'yes': 'below 10c', 'no': '0.43 (model 0.540) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB12 fair 0.27 (44.17 d) model 0.4306: {'yes': 'below 10c', 'no': '0.48 (model 0.569) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB05 fair 0.24 (37.17 d) model 0.3945: {'yes': 'below 10c', 'no': '0.51 (model 0.605) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR14 fair 0.11 (74.12 d) model 0.0605: {'yes': 'below 10c', 'no': '0.64 (model 0.940) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR07 fair 0.075 (67.17 d) model 0.0475: {'yes': 'below 10c', 'no': '0.67 (model 0.953) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN31 fair 0.0525 (32.17 d) model 0.0033: {'yes': 'below 10c', 'no': '0.69 (model 0.997) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN24 fair 0.045 (25.17 d) model 0.0008: {'yes': 'below 10c', 'no': '0.70 (model 0.999) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN17 fair 0.025 (18.17 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN10 fair 0.015 (11.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN03 fair 0.015 (4.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB28 fair 0.07 (60.17 d) model 0.0353: {'yes': 'below 10c', 'no': '0.68 (model 0.965) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB21 fair 0.085 (53.17 d) model 0.0244: {'yes': 'below 10c', 'no': '0.66 (model 0.976) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB14 fair 0.075 (46.17 d) model 0.0152: {'yes': 'below 10c', 'no': '0.67 (model 0.985) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB07 fair 0.065 (39.17 d) model 0.008: {'yes': 'below 10c', 'no': '0.68 (model 0.992) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27MAY31 fair 0.5275 (152.12 d) model 0.5809: {'yes': '0.27 (model 0.581)', 'no': '0.22 (model 0.419)'}
  - KXBTCPRICE-40000-27MAR31 fair 0.4175 (91.12 d) model 0.4527: {'yes': '0.16 (model 0.453)', 'no': '0.33 (model 0.547)'}
  - KXBTCPRICE-40000-27JUN30 fair 0.55 (182.12 d) model 0.6218: {'yes': '0.30 (model 0.622)', 'no': '0.20 (model 0.378)'}
  - KXBTCPRICE-40000-27JAN31 fair 0.195 (32.17 d) model 0.1783: {'yes': 'below 10c', 'no': '0.55 (model 0.822) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN10 fair 0.06 (11.17 d) model 0.0186: {'yes': 'below 10c', 'no': '0.69 (model 0.981) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN03 fair 0.02 (4.17 d) model 0.0001: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27FEB28 fair 0.325 (60.17 d) model 0.3406: {'yes': 'below 10c', 'no': '0.42 (model 0.659) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27APR30 fair 0.4725 (121.12 d) model 0.5259: {'yes': '0.22 (model 0.526)', 'no': '0.27 (model 0.474)'}
  - KXBTCPRICE-25000-27MAY31 fair 0.105 (152.12 d) model 0.0893: {'yes': 'below 10c', 'no': '0.64 (model 0.911)'}
  - KXBTCPRICE-25000-27MAR31 fair 0.085 (91.12 d) model 0.0232: {'yes': 'below 10c', 'no': '0.66 (model 0.977)'}
  - KXBTCPRICE-25000-27JUN30 fair 0.145 (182.12 d) model 0.1263: {'yes': 'below 10c', 'no': '0.60 (model 0.874)'}
  - KXBTCPRICE-25000-27JAN31 fair 0.025 (32.17 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27JAN10 fair 0.015 (11.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27FEB28 fair 0.06 (60.17 d) model 0.0045: {'yes': 'below 10c', 'no': '0.69 (model 0.996) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27APR30 fair 0.105 (121.12 d) model 0.0529: {'yes': 'below 10c', 'no': '0.64 (model 0.947)'}
  - KXBTCPRICE-130000-27MAY13 fair 0.035 (133.54 d) model 0.0069: {'yes': 'below 10c', 'no': '0.71 (model 0.993)'}
  - KXBTCPRICE-130000-27MAR18 fair 0.02 (77.54 d) model 0.0005: {'yes': 'below 10c', 'no': '0.73 (model 0.999) not placed: $5.00 cap'}
  - KXBTCPRICE-130000-27JUN10 fair 0.055 (161.54 d) model 0.0129: {'yes': 'below 10c', 'no': '0.69 (model 0.987)'}
  - KXBTCPRICE-130000-27JUL08 fair 0.065 (189.54 d) model 0.0203: {'yes': 'below 10c', 'no': '0.68 (model 0.980)'}
  - KXBTCPRICE-130000-27APR15 fair 0.035 (105.54 d) model 0.0026: {'yes': 'below 10c', 'no': '0.71 (model 0.997)'}
