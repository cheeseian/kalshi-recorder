# Pilot daily summary 2026-12-25 (ET)

Updated 2026-12-25T22:50:37Z. Mode: **DRY**.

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
- At risk now: $4.71 of $5.00; open positions 0; live since None; duration over: None
- Today: 21 bids placed, 22 cancels
- Last quote 2026-12-25T22:00:00Z: universe 141, skipped {'shard': 68, 'days': 0, 'book': 51, 'mids': 1, 'conflict': 0}, eligible 21, candidates 23, kept 1, placed 13, not placed (cap) 9, at risk 4.715
  - KXBTCMINY-27JAN01-35000.00 fair 0.015 (6.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCMINY-27JAN01-40000.00 fair 0.035 (6.28 d) model 0.0082: {'yes': 'below 10c', 'no': '0.71 (model 0.992)'}
  - KXETHMINY-27JAN01-1250 fair 0.035 (6.28 d) model 0.0058: {'yes': 'below 10c', 'no': '0.71 (model 0.994)'}
  - KXETHMINY-27JAN01-1000 fair 0.015 (6.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCY-27JAN0100-B72500 fair 0.0023 (6.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0045 (6.28 d) model 0.001: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B62500 fair 0.0138 (6.28 d) model 0.0149: {'yes': 'below 10c', 'no': '0.73 (model 0.985)'}
  - KXBTCY-27JAN0100-B57500 fair 0.076 (6.28 d) model 0.1154: {'yes': 'below 10c', 'no': '0.67 (model 0.885)'}
  - KXBTCY-27JAN0100-B52500 fair 0.3682 (6.28 d) model 0.3705: {'yes': '0.11 (model 0.371)', 'no': '0.38 (model 0.629)'}
  - KXBTCY-27JAN0100-B47500 fair 0.3962 (6.28 d) model 0.3921: {'yes': '0.14 (model 0.392)', 'no': '0.35 (model 0.608)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0907 (6.28 d) model 0.1018: {'yes': 'below 10c', 'no': '0.65 (model 0.898)'}
  - KXBTCY-27JAN0100-B37500 fair 0.0188 (6.28 d) model 0.0042: {'yes': 'below 10c', 'no': '0.73 (model 0.996)'}
  - KXBTCY-27JAN0100-B32500 fair 0.007 (6.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B27500 fair 0.0025 (6.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-T1000.00 fair 0.0085 (6.28 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2375 fair 0.0015 (6.28 d) model 0.0002: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2125 fair 0.0093 (6.28 d) model 0.0088: {'yes': 'below 10c', 'no': '0.74 (model 0.991)'}
  - KXETHY-27JAN0100-B1875 fair 0.0653 (6.28 d) model 0.1573: {'yes': 'below 10c', 'no': '0.68 (model 0.843)'}
  - KXETHY-27JAN0100-B1625 fair 0.6695 (6.28 d) model 0.5739: {'yes': '0.41 (model 0.574)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.223 (6.28 d) model 0.2544: {'yes': 'below 10c', 'no': '0.52 (model 0.746)'}
  - KXETHY-27JAN0100-B1125 fair 0.016 (6.28 d) model 0.0054: {'yes': 'below 10c', 'no': '0.73 (model 0.995)'}
