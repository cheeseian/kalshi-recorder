# Pilot daily summary 2026-12-28 (ET)

Updated 2026-12-28T22:10:00Z. Mode: **DRY**.

## H149 far-OTM 5pm maker NO

- Kill: not triggered; rules {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}
- Realized P&L (cumulative): $+0.00; losing fills 0/3; filled orders 0/40
- At risk now: $1.92 of $3.96; live since None; duration over: None
- KXBTCD-26DEC2817: S0 48609.29 sd 0.011195 target 49432.43 K 49499.99 (KXBTCD-26DEC2817-T49499.99) yes bid/ask 0.03/0.04 q 0.96 size 2.0 cancel level 49054.64 -> place 
- KXETHD-26DEC2817: S0 1544.17 sd 0.011124 target 1570.15 K 1589.99 (KXETHD-26DEC2817-T1589.99) yes bid/ask 0.01/0.02 q 0.98 size 2.0 cancel level 1567.08 -> place 
- level hit KXETHD-26DEC2817: high 1568.11 >= 1567.08 at 2026-12-28T21:21:06Z
- SETTLED KXBTCD-26DEC2817-T49499.99: no, P&L +0.00, cumulative +0.00
- SETTLED KXETHD-26DEC2817-T1589.99: no, P&L +0.00, cumulative +0.00

## H146 dump catcher

- Kill: not triggered; rules {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}
- Realized P&L (cumulative): $+0.00; worst event (None, 0.0); fills 0/40; mean/ct None; print-throughs filled 0/0
- At risk now: $4.75 of $5.00; open positions 0; live since None; duration over: None
- Today: 73 bids placed, 73 cancels
- Last quote 2026-12-28T22:00:00Z: universe 147, skipped {'shard': 74, 'days': 0, 'book': 55, 'mids': 0, 'conflict': 0}, eligible 18, candidates 19, kept 12, placed 1, not placed (cap) 6, at risk 4.755
  - KXBTCMINY-27JAN01-40000.00 fair 0.025 (3.29 d) model 0.0035: {'yes': 'below 10c', 'no': '0.72 (model 0.996)'}
  - KXETHMINY-27JAN01-1250 fair 0.0375 (3.29 d) model 0.0007: {'yes': 'below 10c', 'no': '0.71 (model 0.999)'}
  - KXBTCY-27JAN0100-B67500 fair 0.002 (3.29 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B62500 fair 0.0052 (3.29 d) model 0.0007: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B57500 fair 0.0297 (3.29 d) model 0.0291: {'yes': 'below 10c', 'no': '0.72 (model 0.971)'}
  - KXBTCY-27JAN0100-B52500 fair 0.2742 (3.29 d) model 0.2972: {'yes': 'below 10c', 'no': '0.47 (model 0.703)'}
  - KXBTCY-27JAN0100-B47500 fair 0.5637 (3.29 d) model 0.5457: {'yes': '0.31 (model 0.546)', 'no': '0.18 (model 0.454)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0968 (3.29 d) model 0.1256: {'yes': 'below 10c', 'no': '0.65 (model 0.874)'}
  - KXBTCY-27JAN0100-B37500 fair 0.0105 (3.29 d) model 0.0018: {'yes': 'below 10c', 'no': '0.73 (model 0.998)'}
  - KXBTCY-27JAN0100-B32500 fair 0.0035 (3.29 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B27500 fair 0.002 (3.29 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B22500 fair 0.0015 (3.29 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-T1000.00 fair 0.0025 (3.29 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B2125 fair 0.0015 (3.29 d) model 0.0003: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B1875 fair 0.0245 (3.29 d) model 0.0507: {'yes': 'below 10c', 'no': '0.72 (model 0.949)'}
  - KXETHY-27JAN0100-B1625 fair 0.6995 (3.29 d) model 0.6269: {'yes': '0.44 (model 0.627)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.2552 (3.29 d) model 0.3205: {'yes': 'below 10c', 'no': '0.49 (model 0.679)'}
  - KXETHY-27JAN0100-B1125 fair 0.0065 (3.29 d) model 0.0016: {'yes': 'below 10c', 'no': '0.74 (model 0.998) not placed: $5.00 cap'}
