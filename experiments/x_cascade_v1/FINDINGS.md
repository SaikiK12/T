# FINDINGS: x_cascade_v1 (R870), endogeneity and leverage gauges against 2x carry liquidation days

**Verdict: NULL0 for all four gauges** (gate 0, seen data to 2026-09-30, PREREG sha256 `9558bc8a`). G3 (Kraken
liquidation share) passes the predictive test by a wide margin but fails the money test: a daily 2x/1x cap on it
loses to both static 2x and static 1x. No reserved sample was read; no forward lane is proposed.

Run: `OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/cascade_run.py` (verifies the PREREG first; about 1 minute).
Outputs in `results/`: `summary.json`, `logit.csv`, `books.csv`, `basket.csv`, `gauges_market.csv`,
`gauges_coin.csv.gz`; post hoc: `posthoc_g3_xprev.json`, `book_decomposition.json`.

## Event count and power (frozen before any gauge statistic)
- Broad basket (101 coins, 852 days): 1 near-liquidation day (2025-10-10, Kraken long at 0.979 of the 2x distance) and
  no liquidation, so the basket is a monitor and only gets a description.
- Coin pairs (isolated): 463 leg-days at >= 0.8 of the distance on 242 days (249 at >= 1); MDE 0.44 per sd (odds ratio
  1.56) at 80% power, one-sided alpha 0.0125.

## Gauges (known at 24:00 UTC of t-1)
- G1 Hawkes ML n of extreme 1m moves (BTC/ETH/SOL Binance USD-M pooled, 7 days): 1,011 of 1,035 days fitted (>= 20
  events; median 122 events). Mean n 0.63 (sd 0.14, range 0.19-0.92); median beta 0.41 per minute, so the memory is
  about 2.5 minutes. G1c count n: mean 0.60 (sd 0.13).
- G2 Kraken OI / 7-day volume z-score and G3 Kraken liquidation share z-score per coin, 90-day windows.

## Primary and secondary logits (coin pairs, control log EVT ES99 + Kraken-leg dummy, day-clustered CR1)
| Gauge | Rows (dropped) | Near events | OR per sd near (t) | Liquidation OR (t) | VaR99 violation OR (t) | Passes (a) t >= 2.24 |
|---|---|---|---|---|---|---|
| G1 Hawkes n | 137,473 (3,230) | 456 | 1.22 (2.11) | 1.18 (1.45) | 1.27 (2.40) | no |
| G1c count n | 140,703 (0) | 463 | 1.15 (1.56) | 1.10 (1.11) | 1.12 (0.76) | no |
| G2 OI/volume | 134,999 (5,704) | 386 | 0.92 (-0.62) | 0.84 (-1.03) | 0.88 (-1.73) | no |
| G3 liquidation share | 136,839 (3,864) | 397 | 1.31 (6.00) | 1.30 (4.78) | 1.28 (4.75) | yes |
- The ES99 control itself: coefficient 1.77-1.91 (t 7.7-12.6) on near-liquidation. On VaR99 violations its
  coefficient is negative (-0.47 to -0.66, t -4.8 to -5.2): TAILEVT's 99% VaR is broken more often on days it
  forecasts as calm, which fits the "blind to jumps" finding.
- G3 against the program: program trials 9,786,614 give a one-sided Bonferroni z of 5.73. G3's t of 6.00 is above it.
  Post hoc (not in the PREREG), with the previous day's move added, G3 keeps t 5.87 (previous move t 3.90).

## Dynamic 2x/1x book vs static (101 pairs, 63,936 pair-days, 175.2 pair-years, daily rebalance, isolated)
| Policy | Mean L | Days at 1x | Liquidations (per pair-year) | Worst y | Net bp/day at 1x / 2x / 3x costs |
|---|---|---|---|---|---|
| static 1x | 1.00 | 100% | 20 (0.11) | 2.87 | 1.38 / 1.38 / 1.37 |
| static 2x | 2.00 | 0% | 185 (1.06) | 7.18 | -0.25 / -0.29 / -0.34 |
| cap on G1 | 1.94 | 6.3% | 172 (0.98) | 7.18 | -0.61 / -1.23 / -1.85 |
| cap on G1c | 1.93 | 7.0% | 171 (0.98) | 7.18 | -0.29 / -0.62 / -0.95 |
| cap on G2 | 1.90 | 10.2% | 170 (0.97) | 7.18 | -0.81 / -1.45 / -2.09 |
| cap on G3 | 1.90 | 10.1% | 152 (0.87) | 7.18 | -1.84 / -3.96 / -6.09 |
- Parity: static 1x and 2x reproduce TAILEVT's `interval_book` exactly (20 and 185 liquidations).
- At 2x costs, the G3 cap's carry falls from 3.37 to 3.21 bp/day, and liquidation losses fall from 3.67 to 2.99.
  Switching costs 4.18 bp/day, against 0 for static 2x (`book_decomposition.json`): every change between 2x and 1x
  pays TAILEVT's `COST` (25.6 bp per unit of notional traded, both legs).
- Worst y stays at 7.18: the worst coin day comes without any warning from these gauges.
- Cash comparison: only static 1x clears the bill (1.38 vs 1.22 bp/day in the lab's allocator, 1.13 for the 3-month
  T-bill). It stays below the stake's bar of 1.52.

## Basket (monitor, descriptive)
On the eve of 2025-10-10, each gauge against its trailing 365 days: G1 0.70 (59th percentile), G1c 0.64 (49th), G2
median z 1.00 (93rd), G3 median z 0.38 (85th). Under the frozen 90th-percentile rule only G2 would have cut the basket
to 1x that day, and G2 has the wrong sign on the coin panel. On the four other worst basket days (y 0.53-0.60) no
gauge was above its 90th percentile, except G3 on 2025-02-03 (99th); G1 is missing on 2025-05-08 (fewer than 20
events) and reached the 86th percentile on 2025-11-07.

## Data checks
- `klines_1m` BTCUSDT against the `binance_1m` USD-M monthly zip for 2025-10: 44,640 minutes, maximum close difference
  0. Both come from data.binance.vision, so this checks the build.
- Kraken analytics daily trade volume against Kraken charts 1h trade candles summed by UTC day (PF_XBTUSD, 122 days
  2026-06..09, TAILEVT's data): ratio median 1.000 (p05-p95 1.000).

## Not checked
Binance 5-minute metrics (OI, long/short) were not fetched; there is no new dataset. Not checked either: the power-law
kernel on real data (simulated only); Kraken mark instead of the panel's trade lows; the basket book under a cap;
k = 3, 7 books; the intraday timing of the switch (applied at the close at TAILEVT's cost); hysteresis or other
thresholds, which would be a new lane. Trials: 16 (4 gauges x 3 outcomes + 4 books).
