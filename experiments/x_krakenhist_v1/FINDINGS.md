# FINDINGS: x_krakenhist_v1 (R920). Kraken funding rebuilt for 2024-2025: the liquid half of CARRY_KHL paid, below cash

PREREG `77730b46` frozen in bd4188751 after the calibration and power steps, before any carry P&L or out-of-time
read. Fetch: `scripts/krakenhist_fetch.py fetch` (1,426 requests, all ending before 2025-12-17). Read once:
`scripts/x_krakenhist_read.py run` (written after the freeze, before the read; its sha256 is in
`results/summary.json`) -> `results/summary.json`, `daily.csv`, `trades.csv`.

## Verdict
- **T0 (method): PASS at the freeze, on liquid coin-days only.** Over all 106 coins the mark-based rebuild fails the
  gate (validation daily corr 0.36). On coin-days with a trailing 30-day median Kraken volume of at least $250k it
  passes (48 coins, 6,711 validation coin-days: daily corr 0.973, mean error +0.13 bp/day, MAE 0.90; 14-day sums
  corr 0.987; sign of the daily KHL gap D right on 92.7% of days). Thin books cannot be rebuilt from the mark.
- **T1 (decisive): PASS by its frozen rule, below cash.** R275's book, unchanged, on admitted coin-days,
  2024-01-22..2025-12-16 (695 book days, 92 coins, 485 trades on 84 coins, 19.9 of 20 slots held):

| Cost per leg | bp/day of book capital | NW t | %/yr |
|---|---|---|---|
| 7 bp (1x) | +1.09 | 8.63 | +4.0 |
| **14 bp (2x, decisive)** | **+0.62** | **4.18** | **+2.2** |
| 21 bp (3x) | +0.14 | 0.80 | +0.5 |

  - Halves at 2x: 2024 +0.43 (t 1.74), 2025 +0.80 (t 5.13). Funding share of gross 0.97. Max drawdown of the 2x
    running sum -59 bp of capital; the top 10 days hold 28% of the total.
  - Against the hurdles: cash is 1.13 bp/day and the stake bar 1.52. **At 2x the liquid book earns about half of
    cash.** It is a real, small, positive carry, not an investable edge.
  - The same admitted book on the published rates, 2025-12-17..2026-09-30: 2x +0.77 (t 3.95). The out-of-time level
    matches the in-sample level of the liquid part. R508's 6.17 bp/day at 2x comes from the thin coins this method
    cannot rebuild (R508: 97% of the return from coins under $100k a day).
- **T2 (label): no EEA-launch effect.** Around 2025-05-20 (120 days a side, 46 admitted coins a day): |D| 4.10 ->
  3.80 bp/day (contrast -0.30, placebo p 0.42 over 358 placebo dates); signed D -2.35 -> -2.16 (p 0.21); the book's 2x
  net 1.20 -> 0.79 (p 0.84). The gap did not appear or widen when EU clients arrived, on liquid coins.
- **T3 (label): no measurable decay on the liquid book.** Monthly 2x net 2024-01..2026-09: log-linear slope -0.016
  per month (t -0.64) over 23 positive months, half-life 43 months (95% CI 10.6 to infinity); 10 of 33 months are
  non-positive. SEGMENT's 6.1 months (R883, all coins, 2026 only) lies below this CI's lower bound: the fast decay is
  a thin-coin, 2026 feature, or noise; the liquid carry shows none.

## Static facts (step 1)
- Kraken's spec (article 4844359082772, live gb and EEA pages, Wayback 2023-12-10..2025-05-23; sha256 in
  `data/kraken_hist_20261223/fetch_log.jsonl`): premium of the impact mid over the real-time index, 60 minutely
  values, mean of the middle 30; rate = average premium / n per hour, set for the next hour; no interest term.
- **The formula changed on 2026-06-02**: n 24 -> 8 and the cap 0.25% -> 0.5% an hour. Dated by the captures (n = 24 on
  every capture to 2025-05-23, n = 8 live) and by the pooled slope of 24 x published rate on the mark premium:
  0.71-0.86 every day 2026-05-26..06-01, 1.70-2.22 every day 06-02..06-09. Kraken's funding became three times as
  sensitive to the same premium from June 2026. Every CARRY_KHL history spanning June 2026 mixes the two regimes.

## Forecasts (written at the freeze)
| Id | Event | p | Outcome |
|---|---|---|---|
| F900 | T1 PASS (2x > 0, NW t >= 2) | 0.40 | 1 |
| F901 | both halves > 0 at 2x | 0.35 | 1 |
| F902 | \|D\| widens after 2025-05-20 (placebo p <= 0.10) | 0.20 | 0 |
| F903 | monthly net slope < 0 with t <= -2 | 0.35 | 0 |

Resolve rows F924-F927 (written as F900r-F903r by the unit, whose block had no spare id; renumbered by the
orchestrator before merge from Kiro's F900-F949 block).

## Read against the program
31 trials; program trials 9,787,234. T1's NW t 4.18 is far below the one-sided Bonferroni bar (z about 5.7); the
1x t 8.63 clears it. As a statement that this carry is above zero, it survives at 1x; as money, it is below cash.

## Caveats
- Liquid coin-days only (V* = $250k a day trailing median); the thin coins that carry CARRY_KHL are not tested
  out of time.
- The admission rule was designed after the all-coin gate failed (pooled validation numbers seen), with V* chosen
  on the fit window only.
- Survivorship: today's contracts only. Kraken EEA derivatives opened on 2025-05-20, so before that date a French
  resident could not hold the Kraken leg: the 2024 numbers are history, not an available trade.
- Costs: R275's 7/14/21 bp per leg; Kraken's measured costs in 2026 were 18 bp per leg side (R510).
- No second source for the out-of-time rates exists in the lab; the check is the overlap validation and a
  candle seam (0.0 bp at all 184 joins with INDEXGAP's files).

## Note added by the orchestrator (2026-12-23): why the registry says PARTIAL
The frozen T1 passed. The registry records a passed decisive test as CONFIRMED (as for R884). This lane stays PARTIAL
because T0 admits only liquid coin-days. So the question "did CARRY_KHL pay out of time?" is answered for the
carry's liquid half only. The thin coins that earn 97% of R508's return could not be rebuilt and are untested out of
time.
