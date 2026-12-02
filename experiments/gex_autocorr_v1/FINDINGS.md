# FINDINGS: gex_autocorr_v1 (R540). On Binance, the frozen 5-minute test of dealer gamma is NULL in 2024-2026 (T1 t 0.17); the lab's mechanical model, built from its measured gamma, is excluded above about 2% of its size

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
  plain terms, a slope above about 2% of mech, the model built from the lab's measured gamma, is excluded. Without
  blocks the interval is [−0.024, +0.037].
- **Placebo.** Over 500 within-coin shuffles of gib, the T1 slope sits at the 65th percentile (5-95%: −0.017,
  +0.013).
- **By year (h5, all positions):**

  | Year | Pooled slope (t) | BTC (t) | ETH (t) |
  |---|---|---|---|
  | 2024 | +0.010 (+0.37) | +0.004 (+0.08) | +0.013 (+0.40) |
  | 2025 | +0.003 (+0.21) | +0.003 (+0.18) | +0.006 (+0.14) |
  | 2026 (to 09-30) | −0.026 (−1.41) | −0.010 (−0.57) | −0.162 (−2.67) |

  2024 and 2025 have the published sign at small t (0.37, 0.21). No year reaches |t| 2 in the published direction.
  The only |t| above 2 is ETH in 2026, with the opposite sign (reversal).
- **gib in validation:** BTC median −0.130% of a day's volume (sd 0.257; dealers short 82% of days). ETH −0.052
  (sd 0.090; short 92%). The mean 5-minute autocorrelation is −0.021 (BTC) and −0.017 (ETH), against −0.061 and
  −0.046 in 2023.
- **Discovery against validation:**

  | Trial | 2023 (n 365 per coin) | 2024-26 (n 1,004 per coin) |
  |---|---|---|
  | T1 | +0.040 (t 1.88) | +0.002 (t 0.17) |
  | T1x | +0.107 (t 3.26) | +0.006 (t 0.40) |

## What it says (my reading; only the verdict lines are decided)
- **At 5 minutes, on Binance, the frozen test shows no effect of Deribit dealer gamma on the autocorrelation of BTC
  or ETH.** This is the horizon where Barbon and Buraschi's equity effect is strongest (t −4.8).
- **2023 against 2024-26.** The 2023 discovery leaned the published way in both coins. For T1, the two estimates are
  consistent (+0.040, se 0.021, against +0.002, se 0.011: z 1.6). For T1x the gap is larger (z 2.8), which fits a
  variant chosen after looking at 2023. The cause is not identified. Untested candidates: the ETF regime from
  January 2024, and the shift in gib's spread (ETH sd 0.48 in 2023 against 0.09; BTC 0.13 against 0.26).
- **The size statement.** The lab's mapping of the square-root impact law gives mech, about +0.2 at the median. Its
  inputs are Y = 0.9, which is a metaorder coefficient (Donier-Bonart) assumed to hold for dealer hedges, and a
  shift = impact / move step that I wrote down and did not derive formally. Against that mapping, the data exclude a
  slope above about 2% (upper end 0.023).
  - This bounds the model built from the lab's gib on Binance's 5-minute returns. It says nothing about the dealers'
    true hedging, which the candidates below leave open.
  - With R538 (one hour, linear), the lab's mechanical feedback model has now failed at its own size at two
    horizons.
  - Barbon reports the equity effect per standard deviation: "A unitary standard deviation increase in the gamma
    imbalance proxy is associated to a decrease in autocorrelation between 1.5% and 2%" (PDF p.22, printed p.21). Table VI's
    caption does not say the regressor is standardized (Table II's does), so I do not convert it to the lab's units
    here.
- **The candidates are those of R538, now at a second horizon:**
  - the makers are not the hedgers;
  - the hedge trades on Deribit's own futures, not on Binance (rung g);
  - the hedgers re-hedge rarely, or passively with limit orders, which absorb rather than push;
  - the measured gamma is a small or wrong-signed share of the true dealer book.

  This test cannot tell them apart.
- **Where the GEX ladder stands** (`docs/methods/gex.md`):
  - In crypto, the decided tests of direction are NULL at 5 minutes (R540), at one hour (R538; its verdict is in
    `experiments/kappa_amplify_v1/FINDINGS.md` and `docs/reviews/room_20261125/label_caveats.md`, the registry row
    still reads PENDING) and on the next day's hourly autocorrelation (R292).
  - On its own market, the S&P 500 (R539): T1 NULL and T2 FAIL; the replication flag is met only through 25 crash
    days of 2020.
  - The rungs still open are the hedging venue (g), volatility rather than direction (h, which is where Alexander
    et al. found an effect on Deribit), the change in GEX (i), zero-gamma distance (j), surfaces (k) and 0DTE (l).
  - Under rule 16, GEX is not closed. Rung e at 5 minutes is NULL on Binance; 15 and 30 minutes were reported only
    and stay open.

## Forecasts (`registry/forecasts.csv`)
| Forecast | Event | P | Outcome |
|---|---|---|---|
| F077 | T1 CONFIRMED | 0.17 | 0 |
| F078 | T1x CONFIRMED | 0.26 | 0 |
| F079 | T1m REJECTED | 0.95 | 1 |
| F080 | T1 or T1x REVERSED | 0.03 | 0 |

- **Derivations** (PREREG, "Size, power and forecast"): P = π × power + (1 − π) × α, with π = 0.3 assumed and
  α = 0.0125 (one side of t 2.24, as I wrote it; the exact one-sided tail is 0.0125). F077's power 0.53 is the mean
  of 0.8 (at the discovery size) and 0.25 (at half). F079 (0.95) and F080 (0.03) were judgment calls from the
  discovery interval and the post hoc leanings of R292 and R538; I did not derive them.
- **What lifted F077 and F078.** The discovery placebo (200 shuffles, all below the slope) is in
  `discovery/discovery.log` and `discovery/disc_script.py`; the frozen run script computes its own placebo on
  validation only. T1x was added after discovery, so its discovery t (3.26) is not a fresh test.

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
6. **ETH in 2026** is the only cell with |t| above 2 (−0.162, t −2.67), and it points to reversal when dealers are
   short. It may be a shift in ETH's gib or a real reversal; neither is tested.
7. **σ(d−1)** in mech is the previous day's daily realized volatility built from 5-minute returns (the PREREG calls
   it "the 5-minute realized volatility"; the code sums the day's squared 5-minute returns).

## Trials
- 3 (gate 0), counted by `registry.program_trials()` from this row.

## Corrections after the critic (`docs/reviews/room_20261202/critic_r540.md`)
I checked the items against `summary.json`, the code, `bb.txt` and R292's PREREG, and accepted all fifteen. Nine ran
toward a cleaner story (items 1-9).

| # | Finding | Change |
|---|---|---|
| 1 | The title said dealer gamma "does not change" the autocorrelation | The frozen test is NULL; the interval is a bound |
| 2 | "The mechanical hedging model is excluded" read as a test of real hedging | The bound covers mech built from the lab's gib on Binance |
| 3 | "The square-root law says … 0.2" | The lab's mapping, with Y assumed from metaorders and the step not derived |
| 4 | "Winner's curse" was asserted | T1 consistent across windows (z 1.6); T1x gap z 2.8; cause not identified |
| 5 | "Direction-at-intraday-horizon rungs … are [closed]" | Rung e at 5 minutes is NULL; 15 and 30 minutes reported only |
| 6 | "No year leans the published way at any t" | 2024 and 2025 have the published sign at small t |
| 7 | Barbon's per-SD effect set beside mech without a common unit | Quoted with its unit; standardization not given in Table VI |
| 8 | The 200-shuffle discovery placebo was unsourced | Cited to the discovery folder |
| 9 | T1x's post-discovery origin missing from this page | Stated |
| 10 | Forecast derivations missing | Stated, with the judgment calls named |
| 11 | R292's horizon cited inconsistently | R292 tested the lag-1 autocorrelation of the next day's 24 hourly returns (`experiments/dealerflow_v1/PREREG.md:104-105`); the dossier is corrected |
| 12 | R539 described by its crash flag only | T1 NULL and T2 FAIL added |
| 13 | σ(d−1) mislabelled | Invalidation item 7 |
| 14 | ETH 2026 (t −2.67) not in the invalidation list | Item 6 |
| 15 | R538's registry row reads PENDING | Its verdict is cited from its FINDINGS and the label caveats; the registry is append-only |
