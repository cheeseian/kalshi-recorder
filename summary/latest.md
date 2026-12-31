# Pilot daily summary 2026-12-30 (ET)

Updated 2026-12-31T04:40:50Z. Mode: **DRY**.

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
- Today: 47 bids placed, 31 cancels
- Last quote 2026-12-31T04:00:00Z: universe 147, skipped {'shard': 0, 'days': 105, 'book': 3, 'mids': 0, 'conflict': 0}, eligible 39, candidates 46, kept 8, placed 8, not placed (cap) 30, at risk 4.94
  - KXBTCPRICE-60000-27JAN29 fair 0.285 (30.04 d) model 0.3193: {'yes': 'below 10c', 'no': '0.46 (model 0.681) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN22 fair 0.225 (23.04 d) model 0.2603: {'yes': 'below 10c', 'no': '0.52 (model 0.740) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN15 fair 0.155 (16.04 d) model 0.1821: {'yes': 'below 10c', 'no': '0.59 (model 0.818) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN08 fair 0.075 (9.04 d) model 0.0793: {'yes': 'below 10c', 'no': '0.67 (model 0.921) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB26 fair 0.4425 (58.04 d) model 0.4589: {'yes': '0.19 (model 0.459) not placed: $5.00 cap', 'no': '0.30 (model 0.541) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB19 fair 0.41 (51.04 d) model 0.4331: {'yes': '0.16 (model 0.433) not placed: $5.00 cap', 'no': '0.34 (model 0.567) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB12 fair 0.3775 (44.04 d) model 0.4025: {'yes': '0.12 (model 0.402) not placed: $5.00 cap', 'no': '0.37 (model 0.598) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB05 fair 0.3325 (37.04 d) model 0.3654: {'yes': 'below 10c', 'no': '0.41 (model 0.635) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR14 fair 0.1075 (74.0 d) model 0.0541: {'yes': 'below 10c', 'no': '0.64 (model 0.946) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR07 fair 0.075 (67.04 d) model 0.0421: {'yes': 'below 10c', 'no': '0.67 (model 0.958) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN31 fair 0.0475 (32.04 d) model 0.0026: {'yes': 'below 10c', 'no': '0.70 (model 0.997) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN24 fair 0.04 (25.04 d) model 0.0006: {'yes': 'below 10c', 'no': '0.71 (model 0.999) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN17 fair 0.025 (18.04 d) model 0.0: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN10 fair 0.015 (11.04 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN03 fair 0.015 (4.04 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB28 fair 0.07 (60.04 d) model 0.0309: {'yes': 'below 10c', 'no': '0.68 (model 0.969) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB21 fair 0.08 (53.04 d) model 0.021: {'yes': 'below 10c', 'no': '0.67 (model 0.979) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB14 fair 0.07 (46.04 d) model 0.0128: {'yes': 'below 10c', 'no': '0.68 (model 0.987) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB07 fair 0.06 (39.04 d) model 0.0066: {'yes': 'below 10c', 'no': '0.69 (model 0.993) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27MAY31 fair 0.4825 (152.0 d) model 0.5742: {'yes': '0.23 (model 0.574)', 'no': '0.26 (model 0.426)'}
  - KXBTCPRICE-40000-27MAR31 fair 0.35 (91.0 d) model 0.4454: {'yes': '0.10 (model 0.445)', 'no': '0.40 (model 0.555)'}
  - KXBTCPRICE-40000-27JUN30 fair 0.485 (182.0 d) model 0.6154: {'yes': '0.23 (model 0.615)', 'no': '0.26 (model 0.385)'}
  - KXBTCPRICE-40000-27JAN31 fair 0.1225 (32.04 d) model 0.1718: {'yes': 'below 10c', 'no': '0.62 (model 0.828) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN10 fair 0.055 (11.04 d) model 0.0166: {'yes': 'below 10c', 'no': '0.69 (model 0.983) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN03 fair 0.015 (4.04 d) model 0.0001: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27FEB28 fair 0.255 (60.04 d) model 0.3333: {'yes': 'below 10c', 'no': '0.49 (model 0.667) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27APR30 fair 0.4025 (121.0 d) model 0.5189: {'yes': '0.15 (model 0.519)', 'no': '0.34 (model 0.481)'}
  - KXBTCPRICE-25000-27MAY31 fair 0.105 (152.0 d) model 0.0802: {'yes': 'below 10c', 'no': '0.64 (model 0.920)'}
  - KXBTCPRICE-25000-27MAR31 fair 0.085 (91.0 d) model 0.0196: {'yes': 'below 10c', 'no': '0.66 (model 0.980)'}
  - KXBTCPRICE-25000-27JUN30 fair 0.145 (182.0 d) model 0.1152: {'yes': 'below 10c', 'no': '0.60 (model 0.885)'}
  - KXBTCPRICE-25000-27JAN31 fair 0.025 (32.04 d) model 0.0: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27JAN10 fair 0.015 (11.04 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27FEB28 fair 0.06 (60.04 d) model 0.0035: {'yes': 'below 10c', 'no': '0.69 (model 0.997) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27APR30 fair 0.105 (121.0 d) model 0.0464: {'yes': 'below 10c', 'no': '0.64 (model 0.954)'}
  - KXBTCPRICE-130000-27MAY13 fair 0.035 (133.42 d) model 0.0052: {'yes': 'below 10c', 'no': '0.71 (model 0.995)'}
  - KXBTCPRICE-130000-27MAR18 fair 0.02 (77.42 d) model 0.0003: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-130000-27JUN10 fair 0.045 (161.42 d) model 0.0102: {'yes': 'below 10c', 'no': '0.70 (model 0.990)'}
  - KXBTCPRICE-130000-27JUL08 fair 0.065 (189.42 d) model 0.0166: {'yes': 'below 10c', 'no': '0.68 (model 0.983)'}
  - KXBTCPRICE-130000-27APR15 fair 0.035 (105.42 d) model 0.0019: {'yes': 'below 10c', 'no': '0.71 (model 0.998)'}
