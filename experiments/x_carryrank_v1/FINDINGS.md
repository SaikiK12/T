# FINDINGS: x_carryrank_v1 (R944). Ranking perps by their funding does not pay on Hyperliquid

**Read once on 2026-12-26** (`results/.read_started`, `results/summary.json`; PREREG f3cb6638, commit 74a9c76fc).
**H1: NULL.** Hyperliquid, long the 30 most traded coins' lowest quarter by funding and short the highest, 7 tranches,
9 bp a side (2x): **-3.15 bp/day, -11.5% a year, t -0.70** (minus cash: -4.28 bp/day, t -0.96), 2023-06-11..2026-09-30.

| Book (net, 2x = 9 bp a side) | bp/day | % a year | Sharpe | price | funding | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| Carry, top 30 (H1) | -3.15 | -11.5 | -0.42 | -6.20 | +4.29 | +1.4 | -4.0 | -0.1 | -9.5 |
| Carry, all coins, linear rank | +0.41 | +1.5 | 0.11 | -5.42 | +6.79 | +5.3 | -3.3 | +1.5 | +0.2 |
| Momentum, top 30 | +0.98 | +3.6 | 0.12 | +3.50 | -0.82 | -7.9 | -0.7 | +11.8 | -4.6 |
| Carry and momentum, half each | -2.54 | -9.3 | -0.33 | -3.64 | +2.75 | -5.0 | -6.4 | +9.1 | -11.1 |

- **The funding comes in, the price takes it back.** The shorted crowded coins keep rising more than the held cheap
  ones. A one-day delay gives the same answer (-2.97).
- **The paper on its own venue (labels).** On Binance with the paper's 5 bp, the carry gives Sharpe 1.48 in 2021-2023
  and **0.51 in 2024-2026** (t 0.80, deepest fall 62%), against 1.63 reported after 2024; momentum 1.07 then 0.79; the mix
  1.53 then 0.69. 2021-2023 resembles the paper; the later years do not. One difference not tested: the paper's 63 coins
  were chosen knowing which mattered, this book picks its 30 each day from all listed perps.
- **Older lab result.** R302 (Binance quintiles) found the same: paid in 2021, not since 2025.
- **Card.** The risk-transfer payer exists (funding +4 to +7 bp/day) but the price leg costs more than it pays.

**Forecasts:** F1050 (H1 PASS, 0.25) -> 0. F1051 (Binance 2024-2026 Sharpe >= 1.0, 0.45) -> 0.
**Limits:** Hyperliquid's bars come from a live API (133 of 473 coins stop before 2026-09, so removed coins are partly
present); daily closes, no intraday margin; the power was low for a modest effect (MDE Sharpe 1.56), so this NULL does
not show zero, but the measured sign is negative.
**Closed:** M1370 as built. No forward lane.
