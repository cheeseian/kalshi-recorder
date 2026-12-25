# Pilot daily summary 2026-12-25 (ET)

Updated 2026-12-25T23:40:55Z. Mode: **DRY**.

## H149 far-OTM 5pm maker NO

- Kill: not triggered; rules {'realized<=-3.00': False, 'losing_fills>=3': False, 'fill_after_cancel_level': False}
- Realized P&L (cumulative): $+0.00; losing fills 0/3; filled orders 0/40
- At risk now: $0.00 of $3.96; live since None; duration over: None
- KXBTCD-26DEC2517: S0 49400.0 sd 0.012793 target 50357.09 K 50499.99 (KXBTCD-26DEC2517-T50499.99) yes bid/ask 0.02/0.03 q 0.97 size 2.0 cancel level 49949.99 -> place 
- KXETHD-26DEC2517: S0 1571.01 sd 0.012801 target 1601.47 K 1639.99 (KXETHD-26DEC2517-T1639.99) yes bid/ask None/0.01 q 0.99 size 2.0 cancel level 1605.5 -> place 
- level hit KXBTCD-26DEC2517: high 50077.82 >= 49949.99 at 2026-12-25T21:38:32Z
- SETTLED KXBTCD-26DEC2517-T50499.99: no, P&L +0.00, cumulative +0.00
- SETTLED KXETHD-26DEC2517-T1639.99: no, P&L +0.00, cumulative +0.00

## H146 dump catcher

- Kill: not triggered; rules {'realized<=-2.50': False, 'event<-1.50': False, 'mean<-5c_after_15': False, 'printthrough_fill_rate<30%': False}
- Realized P&L (cumulative): $+0.00; worst event (None, 0.0); fills 0/40; mean/ct None; print-throughs filled 0/0
- At risk now: $4.74 of $5.00; open positions 0; live since None; duration over: None
- Today: 26 bids placed, 27 cancels
- Last quote 2026-12-25T23:00:00Z: universe 141, skipped {'shard': 68, 'days': 0, 'book': 51, 'mids': 1, 'conflict': 0}, eligible 21, candidates 23, kept 9, placed 5, not placed (cap) 9, at risk 4.735
  - KXBTCMINY-27JAN01-35000.00 fair 0.015 (6.25 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCMINY-27JAN01-40000.00 fair 0.035 (6.25 d) model 0.0088: {'yes': 'below 10c', 'no': '0.71 (model 0.991)'}
  - KXETHMINY-27JAN01-1250 fair 0.03 (6.25 d) model 0.0074: {'yes': 'below 10c', 'no': '0.72 (model 0.993)'}
  - KXETHMINY-27JAN01-1000 fair 0.015 (6.25 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCY-27JAN0100-B72500 fair 0.002 (6.25 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0045 (6.25 d) model 0.0007: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B62500 fair 0.0152 (6.25 d) model 0.0123: {'yes': 'below 10c', 'no': '0.73 (model 0.988)'}
  - KXBTCY-27JAN0100-B57500 fair 0.076 (6.25 d) model 0.1045: {'yes': 'below 10c', 'no': '0.67 (model 0.896)'}
  - KXBTCY-27JAN0100-B52500 fair 0.3682 (6.25 d) model 0.3626: {'yes': '0.11 (model 0.363)', 'no': '0.38 (model 0.637)'}
  - KXBTCY-27JAN0100-B47500 fair 0.404 (6.25 d) model 0.4064: {'yes': '0.15 (model 0.406)', 'no': '0.34 (model 0.594)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0885 (6.25 d) model 0.1091: {'yes': 'below 10c', 'no': '0.66 (model 0.891)'}
  - KXBTCY-27JAN0100-B37500 fair 0.017 (6.25 d) model 0.0045: {'yes': 'below 10c', 'no': '0.73 (model 0.996)'}
  - KXBTCY-27JAN0100-B32500 fair 0.007 (6.25 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B27500 fair 0.003 (6.25 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-T1000.00 fair 0.008 (6.25 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2375 fair 0.0015 (6.25 d) model 0.0001: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2125 fair 0.009 (6.25 d) model 0.007: {'yes': 'below 10c', 'no': '0.74 (model 0.993)'}
  - KXETHY-27JAN0100-B1875 fair 0.0653 (6.25 d) model 0.1397: {'yes': 'below 10c', 'no': '0.68 (model 0.860)'}
  - KXETHY-27JAN0100-B1625 fair 0.675 (6.25 d) model 0.5675: {'yes': '0.42 (model 0.568)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.223 (6.25 d) model 0.279: {'yes': 'below 10c', 'no': '0.52 (model 0.721)'}
  - KXETHY-27JAN0100-B1125 fair 0.016 (6.25 d) model 0.0066: {'yes': 'below 10c', 'no': '0.73 (model 0.993)'}
