# Pilot daily summary 2026-12-28 (ET)

Updated 2026-12-29T03:02:17Z. Mode: **DRY**.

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
- At risk now: $4.98 of $5.00; open positions 0; live since None; duration over: None
- Today: 92 bids placed, 92 cancels
- Last quote 2026-12-29T03:00:00Z: universe 147, skipped {'shard': 74, 'days': 0, 'book': 53, 'mids': 2, 'conflict': 0}, eligible 18, candidates 19, kept 10, placed 3, not placed (cap) 6, at risk 4.98
  - KXBTCMINY-27JAN01-40000.00 fair 0.02 (3.08 d) model 0.0017: {'yes': 'below 10c', 'no': '0.73 (model 0.998)'}
  - KXETHMINY-27JAN01-1250 fair 0.0225 (3.08 d) model 0.0002: {'yes': 'below 10c', 'no': '0.72 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0015 (3.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B62500 fair 0.005 (3.08 d) model 0.0006: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B57500 fair 0.0272 (3.08 d) model 0.0306: {'yes': 'below 10c', 'no': '0.72 (model 0.969)'}
  - KXBTCY-27JAN0100-B52500 fair 0.29 (3.08 d) model 0.3251: {'yes': 'below 10c', 'no': '0.46 (model 0.675)'}
  - KXBTCY-27JAN0100-B47500 fair 0.5598 (3.08 d) model 0.544: {'yes': '0.30 (model 0.544)', 'no': '0.19 (model 0.456)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0795 (3.08 d) model 0.0987: {'yes': 'below 10c', 'no': '0.67 (model 0.901)'}
  - KXBTCY-27JAN0100-B37500 fair 0.0088 (3.08 d) model 0.0009: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B32500 fair 0.003 (3.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B27500 fair 0.002 (3.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXBTCY-27JAN0100-B22500 fair 0.0015 (3.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-T1000.00 fair 0.003 (3.08 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B2125 fair 0.0015 (3.08 d) model 0.0003: {'yes': 'below 10c', 'no': '0.74 (model 1.000) not placed: $5.00 cap'}
  - KXETHY-27JAN0100-B1875 fair 0.025 (3.08 d) model 0.0648: {'yes': 'below 10c', 'no': '0.72 (model 0.935)'}
  - KXETHY-27JAN0100-B1625 fair 0.805 (3.08 d) model 0.68: {'yes': '0.55 (model 0.680)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.159 (3.08 d) model 0.2542: {'yes': 'below 10c', 'no': '0.59 (model 0.746)'}
  - KXETHY-27JAN0100-B1125 fair 0.0065 (3.08 d) model 0.0006: {'yes': 'below 10c', 'no': '0.74 (model 0.999) not placed: $5.00 cap'}
