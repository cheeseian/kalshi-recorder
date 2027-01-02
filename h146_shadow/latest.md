# H146 paper shadow (monitoring, not a trial)

Updated 2027-01-02T10:27:04Z; L2 processed through 2027-01-02T06:59:07Z (43 assets).

- Entry fills: **2** (1.0 contracts); closed round trips 1 over 1 events; realized $+0.0274; mean 2.74 c/ct, 90% CI None
- Hold-to-settlement markout None c/ct over 0 settled fills
- Open positions 0: {}
- Resting shadow entry bids 22; paper kill None
- By shard (fills / closed trips): {'2': {'fills': 2, 'trips': 1}}
- Queue: {'at_price_prints': 1, 'at_price_cleared': 0, 'through_prints': 2}
- Bar: H146-prosp: >= 40 fills with completed exit; mean > 0 with event-clustered 90% CI > 0 (read descriptively, spec shadow/spec.md)

| day (UTC) | quotes | eligible (min-max) | eligible by shard (max) | fills | trips closed | max at risk | L2 coverage | not placed |
|---|---|---|---|---|---|---|---|---|
| 2026-12-23 | 7 | 25-27 |  | 0 | 0 | 4.9 | 0.258 | {} |
| 2026-12-24 | 24 | 24-28 |  | 0 | 0 | 4.955 | 0.864 | {} |
| 2026-12-25 | 24 | 21-28 |  | 0 | 0 | 4.94 | 0.85 | {} |
| 2026-12-26 | 24 | 20-23 |  | 0 | 0 | 4.99 | 0.867 | {} |
| 2026-12-27 | 24 | 19-22 |  | 0 | 0 | 4.92 | 0.866 | {} |
| 2026-12-28 | 24 | 18-22 |  | 0 | 0 | 4.915 | 0.801 | {} |
| 2026-12-29 | 24 | 0-18 |  | 0 | 0 | 4.98 | 0.829 | {} |
| 2026-12-30 | 24 | 0-39 | {'2': 39} | 0 | 0 | 4.935 | 0.844 | {} |
| 2026-12-31 | 24 | 27-39 | {'2': 39} | 0 | 0 | 5.0 | 0.844 | {} |
| 2027-01-01 | 24 | 37-101 | {'2': 101} | 2 | 1 | 5.0 | 0.843 | {'fill in last 24 h': 9, 'open position in event': 6} |
| 2027-01-02 | 7 | 99-100 | {'2': 100} | 0 | 0 | 4.87 | 0.239 | {'fill in last 24 h': 10} |
