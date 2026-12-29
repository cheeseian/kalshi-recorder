# Pilot daily summary 2026-12-28 (ET)

Updated 2026-12-29T01:41:49Z. Mode: **DRY**.

## H149 far-OTM 5pm maker NO

- Kill: not triggered; rules {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}
- Realized P&L (cumulative): $+0.00; losing fills 0/3; filled orders 0/40
- At risk now: $0.00 of $3.96; live since None; duration over: None
- KXBTCD-26DEC2817: S0 48609.29 sd 0.011195 target 49432.43 K 49499.99 (KXBTCD-26DEC2817-T49499.99) yes bid/ask 0.03/0.04 q 0.96 size 2.0 cancel level 49054.64 -> place 
- KXETHD-26DEC2817: S0 1544.17 sd 0.011124 target 1570.15 K 1589.99 (KXETHD-26DEC2817-T1589.99) yes bid/ask 0.01/0.02 q 0.98 size 2.0 cancel level 1567.08 -> place 
- level hit KXETHD-26DEC2817: high 1568.11 >= 1567.08 at 2026-12-28T21:21:06Z
- SETTLED KXBTCD-26DEC2817-T49499.99: no, P&L +0.00, cumulative +0.00
- SETTLED KXETHD-26DEC2817-T1589.99: no, P&L +0.00, cumulative +0.00

## H146 dump catcher

- Kill: not triggered; rules {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}
- Realized P&L (cumulative): $+0.00; worst event (None, 0.0); fills 0/40; mean/ct None; print-throughs filled 0/0
- At risk now: $4.86 of $5.00; open positions 0; live since None; duration over: None
- Today: 83 bids placed, 83 cancels
- Last quote 2026-12-29T01:00:00Z: universe 147, skipped {'shard': 74, 'days': 0, 'book': 55, 'mids': 0, 'conflict': 0}, eligible 18, candidates 19, kept 7, placed 6, not placed (cap) 6, at risk 4.855
  - KXBTCMINY-27JAN01-40000.00 fair 0.025 (3.17 d) model 0.0021: {'yes': 'below 10c', 'no': '0.72 (model 0.998)'}
  - KXETHMINY-27JAN01-1250 fair 0.0275 (3.17 d) model 0.0003: {'yes': 'below 10c', 'no': '0.72 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0015 (3.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B62500 fair 0.005 (3.17 d) model 0.0008: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B57500 fair 0.0287 (3.17 d) model 0.0331: {'yes': 'below 10c', 'no': '0.72 (model 0.967)'}
  - KXBTCY-27JAN0100-B52500 fair 0.2847 (3.17 d) model 0.3259: {'yes': 'below 10c', 'no': '0.46 (model 0.674)'}
  - KXBTCY-27JAN0100-B47500 fair 0.5633 (3.17 d) model 0.5371: {'yes': '0.31 (model 0.537)', 'no': '0.18 (model 0.463)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0855 (3.17 d) model 0.1021: {'yes': 'below 10c', 'no': '0.66 (model 0.898)'}
  - KXBTCY-27JAN0100-B37500 fair 0.01 (3.17 d) model 0.001: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B32500 fair 0.0033 (3.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B27500 fair 0.002 (3.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B22500 fair 0.0015 (3.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-T1000.00 fair 0.0025 (3.17 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B2125 fair 0.0015 (3.17 d) model 0.0003: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B1875 fair 0.0315 (3.17 d) model 0.061: {'yes': 'below 10c', 'no': '0.71 (model 0.939)'}
  - KXETHY-27JAN0100-B1625 fair 0.7485 (3.17 d) model 0.6652: {'yes': '0.49 (model 0.665)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.2082 (3.17 d) model 0.2726: {'yes': 'below 10c', 'no': '0.54 (model 0.727)'}
  - KXETHY-27JAN0100-B1125 fair 0.0065 (3.17 d) model 0.0008: {'yes': 'below 10c', 'no': '0.74 (model 0.999) not placed: $5.00 cap'}
