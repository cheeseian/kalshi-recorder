# Pilot daily summary 2026-12-30 (ET)

Updated 2026-12-31T03:30:00Z. Mode: **DRY**.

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
- Last quote 2026-12-31T03:00:00Z: universe 147, skipped {'shard': 0, 'days': 105, 'book': 3, 'mids': 0, 'conflict': 0}, eligible 39, candidates 45, kept 10, placed 6, not placed (cap) 29, at risk 4.94
  - KXBTCPRICE-60000-27JAN29 fair 0.245 (30.08 d) model 0.3027: {'yes': 'below 10c', 'no': '0.50 (model 0.697) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN22 fair 0.2 (23.08 d) model 0.244: {'yes': 'below 10c', 'no': '0.55 (model 0.756) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN15 fair 0.125 (16.08 d) model 0.1675: {'yes': 'below 10c', 'no': '0.62 (model 0.833) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27JAN08 fair 0.0525 (9.08 d) model 0.0697: {'yes': 'below 10c', 'no': '0.69 (model 0.930) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB26 fair 0.4 (58.08 d) model 0.4433: {'yes': '0.15 (model 0.443) not placed: $5.00 cap', 'no': '0.35 (model 0.557) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB19 fair 0.3725 (51.08 d) model 0.4171: {'yes': '0.12 (model 0.417) not placed: $5.00 cap', 'no': '0.37 (model 0.583) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB12 fair 0.33 (44.08 d) model 0.3862: {'yes': 'below 10c', 'no': '0.42 (model 0.614) not placed: $5.00 cap'}
  - KXBTCPRICE-60000-27FEB05 fair 0.3 (37.08 d) model 0.3488: {'yes': 'below 10c', 'no': '0.45 (model 0.651) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR14 fair 0.11 (74.04 d) model 0.0572: {'yes': 'below 10c', 'no': '0.64 (model 0.943) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27MAR07 fair 0.075 (67.08 d) model 0.0447: {'yes': 'below 10c', 'no': '0.67 (model 0.955) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN31 fair 0.05 (32.08 d) model 0.0029: {'yes': 'below 10c', 'no': '0.70 (model 0.997) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN24 fair 0.045 (25.08 d) model 0.0007: {'yes': 'below 10c', 'no': '0.70 (model 0.999) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN17 fair 0.025 (18.08 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN10 fair 0.015 (11.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27JAN03 fair 0.015 (4.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB28 fair 0.07 (60.08 d) model 0.033: {'yes': 'below 10c', 'no': '0.68 (model 0.967) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB21 fair 0.085 (53.08 d) model 0.0226: {'yes': 'below 10c', 'no': '0.66 (model 0.977) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB14 fair 0.075 (46.08 d) model 0.0139: {'yes': 'below 10c', 'no': '0.67 (model 0.986) not placed: $5.00 cap'}
  - KXBTCPRICE-30000-27FEB07 fair 0.065 (39.08 d) model 0.0073: {'yes': 'below 10c', 'no': '0.68 (model 0.993) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27MAY31 fair 0.515 (152.04 d) model 0.5842: {'yes': '0.26 (model 0.584)', 'no': '0.23 (model 0.416)'}
  - KXBTCPRICE-40000-27MAR31 fair 0.37 (91.04 d) model 0.4572: {'yes': '0.12 (model 0.457)', 'no': '0.38 (model 0.543)'}
  - KXBTCPRICE-40000-27JUN30 fair 0.5075 (182.04 d) model 0.6246: {'yes': '0.25 (model 0.625)', 'no': '0.24 (model 0.375)'}
  - KXBTCPRICE-40000-27JAN31 fair 0.155 (32.08 d) model 0.1831: {'yes': 'below 10c', 'no': '0.59 (model 0.817) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN10 fair 0.055 (11.08 d) model 0.0197: {'yes': 'below 10c', 'no': '0.69 (model 0.980) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27JAN03 fair 0.015 (4.08 d) model 0.0001: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27FEB28 fair 0.275 (60.08 d) model 0.3458: {'yes': 'below 10c', 'no': '0.47 (model 0.654) not placed: $5.00 cap'}
  - KXBTCPRICE-40000-27APR30 fair 0.425 (121.04 d) model 0.5297: {'yes': '0.17 (model 0.530)', 'no': '0.32 (model 0.470)'}
  - KXBTCPRICE-25000-27MAY31 fair 0.105 (152.04 d) model 0.0831: {'yes': 'below 10c', 'no': '0.64 (model 0.917)'}
  - KXBTCPRICE-25000-27MAR31 fair 0.085 (91.04 d) model 0.0208: {'yes': 'below 10c', 'no': '0.66 (model 0.979)'}
  - KXBTCPRICE-25000-27JUN30 fair 0.145 (182.04 d) model 0.1187: {'yes': 'below 10c', 'no': '0.60 (model 0.881)'}
  - KXBTCPRICE-25000-27JAN31 fair 0.025 (32.08 d) model 0.0001: {'yes': 'below 10c', 'no': '0.72 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27JAN10 fair 0.015 (11.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27FEB28 fair 0.06 (60.08 d) model 0.0038: {'yes': 'below 10c', 'no': '0.69 (model 0.996) not placed: $5.00 cap'}
  - KXBTCPRICE-25000-27APR30 fair 0.105 (121.04 d) model 0.0485: {'yes': 'below 10c', 'no': '0.64 (model 0.952)'}
  - KXBTCPRICE-130000-27MAY13 fair 0.035 (133.46 d) model 0.0049: {'yes': 'below 10c', 'no': '0.71 (model 0.995)'}
  - KXBTCPRICE-130000-27MAR18 fair 0.02 (77.46 d) model 0.0003: {'yes': 'below 10c', 'no': '0.73 (model 1.000) not placed: $5.00 cap'}
  - KXBTCPRICE-130000-27JUN10 fair 0.045 (161.46 d) model 0.0098: {'yes': 'below 10c', 'no': '0.70 (model 0.990)'}
  - KXBTCPRICE-130000-27JUL08 fair 0.065 (189.46 d) model 0.016: {'yes': 'below 10c', 'no': '0.68 (model 0.984)'}
  - KXBTCPRICE-130000-27APR15 fair 0.035 (105.46 d) model 0.0018: {'yes': 'below 10c', 'no': '0.71 (model 0.998)'}
