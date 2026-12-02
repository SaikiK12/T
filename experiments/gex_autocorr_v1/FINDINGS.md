# FINDINGS: gex_autocorr_v1 (R540). Dealer gamma does not change the 5-minute autocorrelation of BTC or ETH in 2024-2026; the mechanical hedging model is excluded above about 2% of its size

**Verdicts** (frozen rule, `PREREG.md`, "Trials and decision"):

| Trial | Verdict |
|---|---|
| T1 (all positions) | NULL |
| T1x (without block trades) | NULL |
| T1m (size) | **REJECTED** |

- **The run.** One run on 2026-12-02, from PREREG `042a6c84`. The freeze was pushed in `16ea30a5` before the run.
  All 126 inputs matched (`run.log:1`).
- **The tests.** 5 unit tests passed before the freeze.
- **No P&L.** This is a mechanism test.

## Numbers (validation 2024-01-01..2026-09-30, 1,004 days per coin; `run.log`, `results/summary.json`)
Pooled slope of the day's 5-minute autocorrelation on mech (b = 1 is the mechanical square-root model, b = 0 no
effect); Driscoll-Kraay errors, lag 5.

| Spec | Pooled slope (se, t) | BTC slope (t) | ETH slope (t) |
|---|---|---|---|
| **h5, all positions (T1)** | **+0.0018 (0.0107, +0.17)** | +0.0027 (+0.24) | −0.0017 (−0.07) |
| **h5, without blocks (T1x)** | **+0.0062 (0.0157, +0.40)** | +0.0100 (+0.59) | −0.0037 (−0.13) |
| h15 | −0.0058 (0.0183, −0.31) | +0.0007 (+0.04) | −0.0317 (−0.78) |
| h30 | +0.0349 (0.0309, +1.13) | +0.0225 (+0.64) | +0.0843 (+1.23) |
| h5, Barbon's linear form (ac5 on gib; the theory says negative) | −0.0021 (0.0110, −0.20) | −0.0003 (−0.03) | −0.0181 (−0.54) |

- **T1m.** T1's 95% interval is [−0.019, +0.023]. Its upper end is below 0.3, so the size test is REJECTED. In
  plain terms, a dealer-hedging effect larger than about 2% of the mechanical prediction is excluded. Without
  blocks the interval is [−0.024, +0.037].
- **Placebo.** Over 500 within-coin shuffles of gib, the T1 slope sits at the 65th percentile (5-95%: −0.017,
  +0.013).
- **By year (h5, all positions):**

  | Year | Pooled slope (t) | BTC (t) | ETH (t) |
  |---|---|---|---|
  | 2024 | +0.010 (+0.37) | +0.004 (+0.08) | +0.013 (+0.40) |
  | 2025 | +0.003 (+0.21) | +0.003 (+0.18) | +0.006 (+0.14) |
  | 2026 (to 09-30) | −0.026 (−1.41) | −0.010 (−0.57) | −0.162 (−2.67) |

  No year leans the published way at any t. The only |t| above 2 is ETH in 2026, with the opposite sign.
- **gib in validation:** BTC median −0.130% of a day's volume (sd 0.257; dealers short 82% of days). ETH −0.052
  (sd 0.090; short 92%). The mean 5-minute autocorrelation is −0.021 (BTC) and −0.017 (ETH), against −0.061 and
  −0.046 in 2023.
- **Discovery against validation:**

  | Trial | 2023 (n 365 per coin) | 2024-26 (n 1,004 per coin) |
  |---|---|---|
  | T1 | +0.040 (t 1.88) | +0.002 (t 0.17) |
  | T1x | +0.107 (t 3.26) | +0.006 (t 0.40) |

## What it says (my reading; only the verdict lines are decided)
- **At 5 minutes, on Binance, the hedging of Deribit's dealers does not show in the autocorrelation of BTC or ETH.**
  This is the horizon where Barbon and Buraschi's equity effect is strongest (t −4.8). The 2023 discovery leaned
  the published way in both coins. It was the winner's curse, item 1 of the pre-mortem: the same design on three
  more years gives zero.
- **The size statement is the strongest result.** If dealers re-hedged every 5-minute move on Binance against the
  gamma their taker-signed positions imply, the square-root law says the 5-minute autocorrelation would rise by about
  0.2. The data exclude more than about 2% of that (upper end 0.023).
  - This is the second time the mechanical feedback fails at its own size: R538 at one hour (linear), R540 at five
    minutes (square root).
  - Barbon's own equity effect is also small next to the mechanics: −1.5 to −2 points of autocorrelation per
    standard deviation of a gamma imbalance whose 10-90% range is −15% to +37% of a day's volume.
- **The candidates are those of R538, now at a second horizon:**
  - the makers are not the hedgers;
  - the hedge trades on Deribit's own futures, not on Binance (rung g);
  - the hedgers re-hedge rarely, or passively with limit orders, which absorb rather than push;
  - the measured gamma is a small or wrong-signed share of the true dealer book.

  This test cannot tell them apart.
- **Where the GEX ladder stands** (`docs/methods/gex.md`):
  - In crypto, three horizons (5 minutes, 1 hour, 1 day) and three forms (linear, square root, total) are NULL.
  - On its own market, the S&P 500, the original quantity shows only a 25-day crash association (R539).
  - The rungs still open are the hedging venue (g), volatility rather than direction (h, which is where Alexander
    et al. found an effect on Deribit), the change in GEX (i), zero-gamma distance (j), surfaces (k) and 0DTE (l).
  - Under rule 16, GEX is not closed. Its direction-at-intraday-horizon rungs on Binance are.

## Forecasts (`registry/forecasts.csv`)
| Forecast | Event | P | Outcome |
|---|---|---|---|
| F077 | T1 CONFIRMED | 0.17 | 0 |
| F078 | T1x CONFIRMED | 0.26 | 0 |
| F079 | T1m REJECTED | 0.95 | 1 |
| F080 | T1 or T1x REVERSED | 0.03 | 0 |

## What could invalidate it
1. **The venue.** Binance's 5-minute returns may not carry a hedge that trades on Deribit's futures. Deribit's
   futures trades are not held (rung g).
2. **The positions.** Taker-signed flow since 2022-01 with makers read as dealers, Black-Scholes gamma at the last
   IV. If the true dealer gamma is mostly unrelated to this measure, both trials see noise. The test cannot check
   this.
3. **The estimator.** One day's autocorrelation from 287 pairs has a standard error of about 0.06. The pooled slope's
   interval (±0.021) is narrow because there are 2,008 days, not because each day is precise.
4. **The functional form.** mech uses the square-root law with σ and the mean move of the previous day. Barbon's
   linear form is reported and is also null (t −0.20).
5. **Same-day controls.** The log volume and log realized volatility of day d are controls, as Barbon controls for
   the day's volume. If the hedging effect works through the day's volatility, the controls absorb part of it. The
   size bound still applies to what remains.

## Trials
- 3 (gate 0), counted by `registry.program_trials()` from this row.
