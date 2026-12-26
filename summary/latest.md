# Pilot daily summary 2026-12-25 (ET)

Updated 2026-12-26T03:40:28Z. Mode: **DRY**.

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
- At risk now: $4.82 of $5.00; open positions 0; live since None; duration over: None
- Today: 39 bids placed, 40 cancels
- Last quote 2026-12-26T03:00:00Z: universe 150, skipped {'shard': 77, 'days': 0, 'book': 50, 'mids': 1, 'conflict': 0}, eligible 22, candidates 24, kept 14, placed 0, not placed (cap) 10, at risk 4.815
  - KXBTCMINY-27JAN01-35000.00 fair 0.015 (6.06 d) model 0.0001: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCMINY-27JAN01-40000.00 fair 0.035 (6.06 d) model 0.0147: {'yes': 'below 10c', 'no': '0.71 (model 0.985)'}
  - KXETHMINY-27JAN01-1250 fair 0.03 (6.06 d) model 0.01: {'yes': 'below 10c', 'no': '0.72 (model 0.990)'}
  - KXETHMINY-27JAN01-1000 fair 0.015 (6.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.73 (model 1.000)'}
  - KXBTCY-27JAN0100-B72500 fair 0.0027 (6.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B67500 fair 0.0035 (6.06 d) model 0.0006: {'yes': 'below 10c', 'no': '0.74 (model 0.999)'}
  - KXBTCY-27JAN0100-B62500 fair 0.0207 (6.06 d) model 0.0099: {'yes': 'below 10c', 'no': '0.72 (model 0.990)'}
  - KXBTCY-27JAN0100-B57500 fair 0.0765 (6.06 d) model 0.0879: {'yes': 'below 10c', 'no': '0.67 (model 0.912)'}
  - KXBTCY-27JAN0100-B52500 fair 0.3872 (6.06 d) model 0.3317: {'yes': '0.13 (model 0.332)', 'no': '0.36 (model 0.668)'}
  - KXBTCY-27JAN0100-B47500 fair 0.3955 (6.06 d) model 0.4245: {'yes': '0.14 (model 0.425)', 'no': '0.35 (model 0.575)'}
  - KXBTCY-27JAN0100-B42500 fair 0.0748 (6.06 d) model 0.138: {'yes': 'below 10c', 'no': '0.67 (model 0.862)'}
  - KXBTCY-27JAN0100-B37500 fair 0.0168 (6.06 d) model 0.0074: {'yes': 'below 10c', 'no': '0.73 (model 0.993)'}
  - KXBTCY-27JAN0100-B32500 fair 0.006 (6.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B27500 fair 0.0037 (6.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXBTCY-27JAN0100-B22500 fair 0.0015 (6.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-T1000.00 fair 0.0065 (6.06 d) model 0.0: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2375 fair 0.0015 (6.06 d) model 0.0001: {'yes': 'below 10c', 'no': '0.74 (model 1.000)'}
  - KXETHY-27JAN0100-B2125 fair 0.0085 (6.06 d) model 0.0047: {'yes': 'below 10c', 'no': '0.74 (model 0.995)'}
  - KXETHY-27JAN0100-B1875 fair 0.067 (6.06 d) model 0.1139: {'yes': 'below 10c', 'no': '0.68 (model 0.886)'}
  - KXETHY-27JAN0100-B1625 fair 0.718 (6.06 d) model 0.5542: {'yes': '0.46 (model 0.554)', 'no': 'below 10c'}
  - KXETHY-27JAN0100-B1375 fair 0.1847 (6.06 d) model 0.3183: {'yes': 'below 10c', 'no': '0.56 (model 0.682)'}
  - KXETHY-27JAN0100-B1125 fair 0.0095 (6.06 d) model 0.0088: {'yes': 'below 10c', 'no': '0.74 (model 0.991)'}
