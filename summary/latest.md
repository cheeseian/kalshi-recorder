# Pilot daily summary 2026-12-30 (ET)

Updated 2026-12-31T03:50:30Z. Mode: **DRY**.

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
- Today: 39 bids placed, 23 cancels
- Last quote 2026-12-31T03:00:00Z: universe 147, skipped {'shard': 0, 'days': 105, 'book': 3, 'mids': 0, 'conflict': 0}, eligible 39, candidates 45, kept 16, placed 0, not placed (cap) 29, at risk 4.94
  - KXBTCPRICE-60000-27JAN29 fair 0.245 (30.06 d) model 0.298: {'yes': 'below 10c', 'no': '0.50 (model 0.702) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN22 fair 0.2 (23.06 d) model 0.2394: {'yes': 'below 10c', 'no': '0.55 (model 0.761) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN15 fair 0.125 (16.06 d) model 0.1632: {'yes': 'below 10c', 'no': '0.62 (model 0.837) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN08 fair 0.0525 (9.06 d) model 0.0668: {'yes': 'below 10c', 'no': '0.69 (model 0.933) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB26 fair 0.4 (58.06 d) model 0.439: {'yes': '0.15 (model 0.439) not placed: $5.00 cap', 'no': '0.35 (model 0.561) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB19 fair 0.3725 (51.06 d) model 0.4127: {'yes': '0.12 (model 0.413) not placed: $5.00 cap', 'no': '0.37 (model 0.587) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB12 fair 0.33 (44.06 d) model 0.3816: {'yes': 'below 10c', 'no': '0.42 (model 0.618) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB05 fair 0.3 (37.06 d) model 0.3442: {'yes': 'below 10c', 'no': '0.45 (model 0.656) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR14 fair 0.11 (74.02 d) model 0.0579: {'yes': 'below 10c', 'no': '0.64 (model 0.942) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR07 fair 0.075 (67.06 d) model 0.0453: {'yes': 'below 10c', 'no': '0.67 (model 0.955) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN31 fair 0.05 (32.06 d) model 0.003: {'yes': 'below 10c', 'no': '0.70 (model 0.997) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN24 fair 0.045 (25.06 d) model 0.0007: {'yes': 'below 10c', 'no': '0.70 (model 0.999) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN17 fair 0.025 (18.06 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN10 fair 0.015 (11.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN03 fair 0.015 (4.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB28 fair 0.07 (60.06 d) model 0.0335: {'yes': 'below 10c', 'no': '0.68 (model 0.966) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB21 fair 0.085 (53.06 d) model 0.023: {'yes': 'below 10c', 'no': '0.66 (model 0.977) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB14 fair 0.075 (46.06 d) model 0.0142: {'yes': 'below 10c', 'no': '0.67 (model 0.986) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB07 fair 0.065 (39.06 d) model 0.0074: {'yes': 'below 10c', 'no': '0.68 (model 0.993) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27MAY31 fair 0.515 (152.02 d) model 0.5868: {'yes': '0.26 (model 0.587)', 'no': '0.23 (model 0.413)'}
  - KXBTCPRICE-40000-27MAR31 fair 0.37 (91.02 d) model 0.4603: {'yes': '0.12 (model 0.460)', 'no': '0.38 (model 0.540)'}
  - KXBTCPRICE-40000-27JUN30 fair 0.5075 (182.02 d) model 0.627: {'yes': '0.25 (model 0.627)', 'no': '0.24 (model 0.373)'}
  - KXBTCPRICE-40000-27JAN31 fair 0.155 (32.06 d) model 0.1859: {'yes': 'below 10c', 'no': '0.59 (model 0.814) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN10 fair 0.055 (11.06 d) model 0.0205: {'yes': 'below 10c', 'no': '0.69 (model 0.980) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN03 fair 0.015 (4.06 d) model 0.0001: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27FEB28 fair 0.275 (60.06 d) model 0.349: {'yes': 'below 10c', 'no': '0.47 (model 0.651) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27APR30 fair 0.425 (121.02 d) model 0.5326: {'yes': '0.17 (model 0.533)', 'no': '0.32 (model 0.467)'}
  - KXBTCPRICE-25000-27MAY31 fair 0.105 (152.02 d) model 0.0838: {'yes': 'below 10c', 'no': '0.64 (model 0.916)'}
  - KXBTCPRICE-25000-27MAR31 fair 0.085 (91.02 d) model 0.0211: {'yes': 'below 10c', 'no': '0.66 (model 0.979)'}
  - KXBTCPRICE-25000-27JUN30 fair 0.145 (182.02 d) model 0.1196: {'yes': 'below 10c', 'no': '0.60 (model 0.880)'}
  - KXBTCPRICE-25000-27JAN31 fair 0.025 (32.06 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27JAN10 fair 0.015 (11.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27FEB28 fair 0.06 (60.06 d) model 0.0039: {'yes': 'below 10c', 'no': '0.69 (model 0.996) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27APR30 fair 0.105 (121.02 d) model 0.049: {'yes': 'below 10c', 'no': '0.64 (model 0.951)'}
  - KXBTCPRICE-130000-27MAY13 fair 0.035 (133.44 d) model 0.0049: {'yes': 'below 10c', 'no': '0.71 (model 0.995)'}
  - KXBTCPRICE-130000-27MAR18 fair 0.02 (77.44 d) model 0.0003: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-130000-27JUN10 fair 0.045 (161.44 d) model 0.0097: {'yes': 'below 10c', 'no': '0.70 (model 0.990)'}
  - KXBTCPRICE-130000-27JUL08 fair 0.065 (189.44 d) model 0.0158: {'yes': 'below 10c', 'no': '0.68 (model 0.984)'}
  - KXBTCPRICE-130000-27APR15 fair 0.035 (105.44 d) model 0.0017: {'yes': 'below 10c', 'no': '0.71 (model 0.998)'}
