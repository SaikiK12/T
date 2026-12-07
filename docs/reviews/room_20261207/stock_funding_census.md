# Stock-perp funding by venue, two halves of 2026 (gate 0, open files; written after R547's run)

Script: the session scratchpad's `stock_census2.py` (run 2026-12-07). Input: `data/lighter_hist/open/funding`,
`data/kraken_hist/open/funding` and `data/hip3list/funding`, rows t < 2026-11-16. Output: mean funding in %/yr, longs
pay when positive; a cell needs ten days of rows. Kraken's reserved names are not here; their gap by month is in
`experiments/stockperp_gap_v1/FINDINGS.md`.

| Median over names | Lighter | Kraken (open names) | xyz | cash | flx | km | io |
|---|---|---|---|---|---|---|---|
| Feb-Jun | 5.2 | (not listed yet) | 8.5 | 6.9 | 2.8 | 1.6 | none |
| Jul-Nov 15 | 7.2 | 34.2 | 8.1 | 0.0 (dead) | 0.0 (dead) | 0.0 (dead) | 12.0 |

- **cash, flx and km stopped trading their stock perps in June-July 2026.** cash_TSLA has its last price bars in
  early July, km_NVDA and flx_TSLA in June. Their funding files keep hourly rows of exactly 0 afterwards (cash_TSLA:
  100% zero from August). Any read of `hip3list` funding must require fresh prices, or it will count dead markets as
  free longs (refresh queue Q14).
- **Lighter's longs paid 5-7%/yr** (median), near xyz's. Kraken's open names paid 34.2 in the second half.
- **No lead here beyond R547's.** The cheap long legs are Lighter (zero fees) and xyz. The short leg's premium
  changes sign (R547), so any book needs to follow the sign, forward.
