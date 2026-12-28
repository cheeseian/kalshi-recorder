# Pilot daily summary 2026-12-27 (ET)

Updated 2026-12-28T00:41:29Z. Mode: **DRY**.

## H149 far-OTM 5pm maker NO

- Kill: not triggered; rules {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}
- Realized P&L (cumulative): $+0.00; losing fills 0/3; filled orders 0/40
- At risk now: $0.00 of $3.96; live since None; duration over: None
- KXBTCD-26DEC2717: S0 50177.92 sd 0.008359 target 50811.05 K 50999.99 (KXBTCD-26DEC2717-T50999.99) yes bid/ask 0.06/0.07 q 0.93 size 2.0 cancel level 50588.96 -> place 
- KXETHD-26DEC2717: S0 1609.83 sd 0.009837 target 1633.76 K 1669.99 (KXETHD-26DEC2717-T1669.99) yes bid/ask None/0.01 q 0.99 size 2.0 cancel level 1639.91 -> place 
- SETTLED KXBTCD-26DEC2717-T50999.99: no, P&L +0.00, cumulative +0.00
- SETTLED KXETHD-26DEC2717-T1669.99: no, P&L +0.00, cumulative +0.00

## H146 dump catcher

- Kill: not triggered; rules {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}
- Realized P&L (cumulative): $+0.00; worst event (None, 0.0); fills 0/40; mean/ct None; print-throughs filled 0/0
- At risk now: $4.92 of $5.00; open positions 0; live since None; duration over: None
- Today: 53 bids placed, 52 cancels
- Last quote 2026-12-28T00:00:00Z: universe 150, skipped {'shard': 77, 'days': 0, 'book': 51, 'mids': 0, 'conflict': 0}, eligible 22, candidates 24, kept 11, placed 3, not placed (cap) 10, at risk 4.915
  - KXBTCMINY-27JAN01-35000.00 fair 0.015 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCMINY-27JAN01-40000.00 fair 0.0175 (4.21 d) model 0.0062: {'yes': 'below 10c', 'no': '0.73 (model 0.994)'}
  - KXETHMINY-27JAN01-1250 fair 0.025 (4.21 d) model 0.0016: {'yes': 'below 10c', 'no': '0.72 (model 0.998)'}
  - KXETHMINY-27JAN01-1000 fair 0.02 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCY-27JAN0100-B72500 fair 0.002 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0045 (4.21 d) model 0.0001: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B62500 fair 0.0148 (4.21 d) model 0.0034: {'yes': 'below 10c', 'no': '0.73 (model 0.997)'}
  - KXBTCY-27JAN0100-B57500 fair 0.0645 (4.21 d) model 0.0594: {'yes': 'below 10c', 'no': '0.68 (model 0.941)'}
  - KXBTCY-27JAN0100-B52500 fair 0.3982 (4.21 d) model 0.3367: {'yes': '0.14 (model 0.337)', 'no': '0.35 (model 0.663)'}
  - KXBTCY-27JAN0100-B47500 fair 0.415 (4.21 d) model 0.4767: {'yes': '0.16 (model 0.477)', 'no': '0.33 (model 0.523)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0622 (4.21 d) model 0.1205: {'yes': 'below 10c', 'no': '0.68 (model 0.879)'}
  - KXBTCY-27JAN0100-B37500 fair 0.0135 (4.21 d) model 0.0031: {'yes': 'below 10c', 'no': '0.73 (model 0.997)'}
  - KXBTCY-27JAN0100-B32500 fair 0.0033 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B27500 fair 0.0015 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B22500 fair 0.0015 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-T1000.00 fair 0.0035 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2375 fair 0.0015 (4.21 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2125 fair 0.0035 (4.21 d) model 0.0015: {'yes': 'below 10c', 'no': '0.74 (model 0.998)'}
  - KXETHY-27JAN0100-B1875 fair 0.0683 (4.21 d) model 0.0924: {'yes': 'below 10c', 'no': '0.68 (model 0.908)'}
  - KXETHY-27JAN0100-B1625 fair 0.7585 (4.21 d) model 0.6255: {'yes': '0.50 (model 0.625)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.1552 (4.21 d) model 0.2782: {'yes': 'below 10c', 'no': '0.59 (model 0.722)'}
  - KXETHY-27JAN0100-B1125 fair 0.005 (4.21 d) model 0.0024: {'yes': 'below 10c', 'no': '0.74 (model 0.998)'}
