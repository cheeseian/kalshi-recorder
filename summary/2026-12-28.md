# Pilot daily summary 2026-12-28 (ET)

Updated 2026-12-29T02:11:59Z. Mode: **DRY**.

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
- At risk now: $4.92 of $5.00; open positions 0; live since None; duration over: None
- Today: 89 bids placed, 89 cancels
- Last quote 2026-12-29T02:00:00Z: universe 147, skipped {'shard': 74, 'days': 0, 'book': 54, 'mids': 1, 'conflict': 0}, eligible 18, candidates 19, kept 7, placed 6, not placed (cap) 6, at risk 4.915
  - KXBTCMINY-27JAN01-40000.00 fair 0.02 (3.12 d) model 0.0019: {'yes': 'below 10c', 'no': '0.73 (model 0.998)'}
  - KXETHMINY-27JAN01-1250 fair 0.025 (3.12 d) model 0.0002: {'yes': 'below 10c', 'no': '0.72 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0015 (3.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B62500 fair 0.005 (3.12 d) model 0.0007: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B57500 fair 0.0275 (3.12 d) model 0.0309: {'yes': 'below 10c', 'no': '0.72 (model 0.969)'}
  - KXBTCY-27JAN0100-B52500 fair 0.287 (3.12 d) model 0.3222: {'yes': 'below 10c', 'no': '0.46 (model 0.678)'}
  - KXBTCY-27JAN0100-B47500 fair 0.5598 (3.12 d) model 0.5431: {'yes': '0.30 (model 0.543)', 'no': '0.19 (model 0.457)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0855 (3.12 d) model 0.1021: {'yes': 'below 10c', 'no': '0.66 (model 0.898)'}
  - KXBTCY-27JAN0100-B37500 fair 0.0097 (3.12 d) model 0.001: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B32500 fair 0.003 (3.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B27500 fair 0.002 (3.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B22500 fair 0.0015 (3.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-T1000.00 fair 0.0025 (3.12 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B2125 fair 0.0015 (3.12 d) model 0.0003: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B1875 fair 0.0285 (3.12 d) model 0.0613: {'yes': 'below 10c', 'no': '0.72 (model 0.939)'}
  - KXETHY-27JAN0100-B1625 fair 0.778 (3.12 d) model 0.672: {'yes': '0.52 (model 0.672)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.184 (3.12 d) model 0.2656: {'yes': 'below 10c', 'no': '0.56 (model 0.734)'}
  - KXETHY-27JAN0100-B1125 fair 0.0065 (3.12 d) model 0.0007: {'yes': 'below 10c', 'no': '0.74 (model 0.999) not placed: $5.00 cap'}
