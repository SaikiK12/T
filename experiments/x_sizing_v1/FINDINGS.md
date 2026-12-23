# FINDINGS: x_sizing_v1 (R871), sizing the real two-direction Kraken/Hyperliquid carry book

Registry: one row, **R871** (15 trials). `lab integrity` allows one row per lane folder, so the PREREG's labels
R872 (T2), R873 (T3) and R874 (barbell) name parts of that one round; R872-R879 stay unused.

**Verdicts (gate 0, seen data before 2026-10-01; PREREG sha256 `e1cd33ec`, frozen in 511783108 before any outcome):**
- R871 T1 CPPI (M930): **NULL0**. CPPI only pays switching costs on this book.
- R872 T2 G3 collateral pre-positioning: **NULL0**. There is nothing to prevent at 2x, and it adds transfers.
- R873 T3 exact Kelly (M938): **CAP by the frozen rule** (f*/2 = 1.5 < 2). f* sits at the 3x venue cap, so the seen
  data do not bind below 3x; the binding risks lie outside the 297 days.
- R874 barbell (M934): **sleeve 3.3-3.9% of the stake at 1.5x**, about +9 EUR/yr at 10k and +64 at 50k over the ladder.

Run: `OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_sizing.py` (verifies the PREREG; 23 s), then
`scripts/x_sizing_posthoc.py` (post hoc, labelled below) and `scripts/allocate.py run --barbell` (R874; `--barbell-leverage 1`
and `2` wrote `results/barbell_L1`, `results/barbell_L2`). Outputs: `results/summary.json`, `results/accounts_daily.csv`,
`results/posthoc.json`, `research/allocator/barbell.json`. Trials: 6 + 6 + 2 + 1 = 15. The program's Bonferroni bar
does not apply to the NULLs; no hit is claimed.

## Step 0: the real book (description)
R508's committed book (`experiments/xfund_eea_v1/results`), streamed and cut at the first row on or after 2026-10-01:
297 days (2025-12-08..2026-09-30), 204 trades entered (105 HL-long / Kraken-short, 99 Kraken-long / HL-short), 184
closed before the cut. The book earns 7.35 / 6.90 / 6.44 bp/day of capital at 1x leverage and 1x / 2x / 3x costs
(7 / 14 / 21 bp a leg), against the bill's 1.13 and the stake's bar of 1.52. These are in-sample levels; the
allocator's posterior after the forward reads is 1.69.

**Decomposition of the 184 closed trades (bp/day of book capital, 2x costs):**

| Direction | Trades | Price | HL design part | Level part | Costs | Net | Winners |
|---|---|---|---|---|---|---|---|
| HL long / Kraken short | 92 | -0.23 | -0.63 | +5.64 | -0.43 | **+4.35** | 63% |
| Kraken long / HL short | 92 | -0.13 | +0.77 | +1.87 | -0.43 | **+2.08** | 67% |
| Both | 184 | -0.36 | +0.14 | +7.51 | -0.87 | +6.43 | |

The design part is Hyperliquid's interest term (0.01%/8h = 3 bp/day per unit of leg notional), received when HL is
the short leg and paid when it is the long. Its clamp is not modelled. Across both directions it nets to +0.14 bp/day.
The money is the level gap: Kraken's own funding level against Hyperliquid's, mostly on coins where Kraken's longs pay
(the HL-long direction earns twice the other). `research/allocator/population.csv` CARRY_KHL `mechanism` and
`legs_venues` are corrected to say so. Only these two text fields changed; no number the allocator reads.

**Mixed accounts.** Each account holds longs and shorts. On the Kraken account, the net long share of gross notional
averages +0.09 (5-95%: -0.30..+0.60, |max| 0.70). From hourly closes (TAILEVT's `kraken_trade_1h` and `hl_1h`; the
Kraken series stands in for HL's on CHILLGUY and MEW):

| Account path, 297 days | Daily sd | Adverse excursion p99 | Max | Model liquidations/yr at 1 / 1.5 / 2 / 3x |
|---|---|---|---|---|
| Kraken, real (mixed) | 0.95% | 2.97% | 4.31% | 0.002 / 0.008 / 0.019 / 0.075 |
| Hyperliquid, real (mixed) | 0.93% | 3.45% | 9.79% | 0.001 / 0.003 / 0.007 / 0.033 |
| Kraken, all Kraken-long (same coins, days) | 2.08% | 7.40% | 9.93% | 0.37 / 0.69 / 1.11 / 2.31 |
| Hyperliquid, all HL-short | 2.06% | 8.84% | 12.41% | 0.08 / 0.24 / 0.52 / 1.49 |

The model liquidation rates come from AR(1)-GARCH(1,1) plus a GPD on standardized excursions (`lab.tail_evt`,
frac 0.10, 30 exceedances), against centre-split distances of 33.5% / 37.0% at 2x. The one-direction fits sit at the
AR bound (phi -0.5, a + b near 1). Their rates are a contrast only and are unreliable as numbers. F335 (p99 at most
half the one-direction value) holds: 0.40 and 0.39.

**REBALANCE's band rule on the mixed book** (re-centre below 0.6 of the centre distance, 1 USD a transfer): 0
transfers a year at 1, 1.5 and 2x, and 2.5 at 3x, with 0 near-liquidation days (closest 0.24 of the distance at 2x).
The one-direction counterfactual needs 1.2 / 3.7 / 4.9 / 12.3 a year. REBALANCE's 2.6-8.9 a year (its 20-coin
one-direction basket) overstates what the real book needs.

**Data check.** The pair's price part rebuilt from hourly closes, against the committed daily price part (xfund's own
daily candles), has a daily correlation of only 0.46 (means -0.07 and -0.68 bp). The price part is the basis between
two venues' closes, so it is sensitive to source and timing. The account-level moves, which the tails use, were not
checked against a second source.

## T1 (R871, M930): CPPI
Floor at 90% of the running peak, L_max 3, daily, 25.6 bp per unit of notional changed and REBALANCE's 10k transfer
row. The paths run at the in-sample level.

| Book (2x costs) | Mean l | E log bp/day | Skew | Max DD | Worst month | Switching bp/day | Floor breaches |
|---|---|---|---|---|---|---|---|
| CPPI m 3 | 0.30 | 2.03 | 0.38 | 0.18% | +0.32% | 0.022 | 0 |
| constant 0.30 | 0.30 | 2.05 | 0.39 | 0.18% | +0.32% | 0.013 | 0 |
| CPPI m 4 | 0.40 | 2.70 | 0.38 | 0.23% | +0.42% | 0.033 | 0 |
| constant 0.40 | 0.40 | 2.73 | 0.39 | 0.23% | +0.43% | 0.017 | 0 |
| constant 1 / 1.5 / 2 | 1 / 1.5 / 2 | 6.83 / 10.22 / 13.60 | 0.39 | 0.59 / 0.88 / 1.17% | +1.08 / +1.62 / +2.17% | 0.04-0.09 | 0 |
| CPPI m 20.4 (mean 2x, secondary) | 2.00 | 13.03 | 0.37 | 1.21% | +1.98% | 0.49 | 0 |

- **Test.** CPPI minus matched constant is -0.012 (m 3) and -0.022 (m 4) bp/day at 2x costs, NW t -5.5, Holm
  p 1.0. At 1x and 3x costs the figures are -0.012/-0.021 and -0.013/-0.023. The q99 one-year loss is equal within
  0.1 point.
- **Why.** The 10% cushion caps exposure near 0.1 m, and a hedged carry with no momentum after losses gives the floor
  nothing to protect (the Kaminski-Lo identity in ATLAS-T).
- **Post hoc, posterior level** (1.69 bp/day, `posthoc.json`):

  | Book | Mean 1y | 1-in-20 1y | 1-in-100 1y | P(loss 1y) |
  |---|---|---|---|---|
  | constant 2x | +12.4% | -0.8% (a gain) | 5.3% | 3.9% |
  | CPPI m 20.4 | +8.2% | 2.4% | 5.7% | 11.7% |

  After a drawdown, CPPI de-levers and stays there (cash lock).
- **Gap risk.** The jump model gives P(floor breach in a year) 0.1% at 1x and 0.7% at 2x (in-sample level) or 1.2%
  (posterior level).

## T2 (R872): G3 collateral pre-positioning
Near-liquidation days are days with an excursion of at least 0.8 of the distance. Cells read band / band + G3.

| Book | L | Near days | Liquidations | Transfers/yr |
|---|---|---|---|---|
| real mixed, 297 d (10 trigger days) | 1.5 / 2 / 3 | 0/0, 0/0, 0/0 | 0/0 | 0 / 8.6, 0 / 8.6, 2.5 / 11.1 |
| one-direction basket, 2024-01..2026-09 (1,004 d, 125 trigger days) | 1.5 / 2 / 3 | 0/0, 0/0, 2/2 | 0/0, 0/0, 1/1 | 5.1 / 40.0, 10.2 / 45.8, 24.4 / 58.9 |

The real book is a monitor (fewer than 5 near days). On the basket, the 2x cut is undefined (0 near days) and the 3x
liquidation happens either way. NULL0.

## T3 (R873, M938): exact Kelly
X is the daily net at 1x leverage and 2x costs. The left tail below the 10th percentile is replaced by GPD draws
(xi -0.24, a bounded tail; worst draw -0.66%/day). Per-side liquidation jumps come from Step 0. There are 200,000
draws and f runs over [0, 3].

| Level | Mean / sd bp/day | f* | f*/2 | mu/sigma^2 | Growth bp/day at 1 / 1.5 / 2 / 3x |
|---|---|---|---|---|---|
| posterior (primary) | 1.69 / 18.6 | 3.00 (cap) | 1.50 | 48.7 | 1.59 / 2.35 / 3.07 / 4.13 |
| in sample | 6.90 / 18.6 | 3.00 (cap) | 1.50 | 198.8 | 6.80 / 10.15 / 13.47 / 19.73 |

- **No binding tail in the sample.** f* stays at 3.00 with the empirical X alone, and with the jumps but without the
  GPD splice (post hoc). The ATLAS-T warning (mean-variance over-levers negative skew) is real for a one-direction leg
  but does not bite on this hedged, netted book within 297 days.
- **Crash stress (post hoc).** The allocator's crash wick of 43.8% (2025-10-10, `scripts/allocate.py CRASH_WICK`),
  applied to each day's net exposure, liquidates an account on 0% of days at 1.5x and 2x and on 19% of days at 3x. An
  all-one-direction account would be liquidated at 2x (43.8% > 33.5%). That, and venue failure, are what argue
  against 3x, not the sample.

## R874 (M934): the owner's barbell
The core is the ladder after tax. The sleeve is CARRY_KHL alone at 1.5x (T3's rule) in the allocator v2 scenarios
(EUR after tax, every v2 hook on, S 20,000, seed 20261222). The rule is w x stake x q99 <= the core's yearly interest.

| Stake | Sleeve | Sleeve q99 1y | EUR/yr | Ladder | Over ladder | P(loss 1y) | 1-in-20 | 1-in-100 | P(beat ladder) |
|---|---|---|---|---|---|---|---|---|---|
| 2k | 3.3% (65 EUR) | 50.3% | 32.1 | 34.0 | -1.9 | 1.0% | gain 24 | 0 | 42% |
| 10k | 3.8% (378 EUR) | 43.3% | 179.1 | 170.0 | +9.1 | 1.0% | gain 136 | 0 | 72% |
| 25k | 3.9% (963 EUR) | 42.4% | 454.4 | 425.0 | +29.4 | 1.0% | gain 346 | 0 | 75% |
| 50k | 3.8% (1,911 EUR) | 42.2% | 900.3 | 836.3 | +64.0 | 1.0% | gain 685 | 0 | 77% |

- **Leverage.** At 2x (`results/barbell_L2`) the gain over the ladder is -3.2 / +13.8 / +44.9 / +97.2; at 1x it is
  -0.9 / +2.8 / +9.7 / +22.7.
- **Venue failures set the sleeve's q99, not the carry.** The q99 is 42.7% with the venue shocks and 8.7% without
  (1.5x, 10k, post hoc). Without them the rule would allow a sleeve of about 16% at a flat 1.7% core. By
  construction the barbell loses nothing beyond the year's interest in 99 years out of 100.
- **Against Kelly-CVaR.** Allocator v2 instead puts 41% at 2x (+201 EUR/yr at 10k) and accepts a 1-in-20 loss of
  about 3%.
- **R509 and decay (post hoc, `results/barbell_r509.json`, 10k / 25k / 50k over the ladder).** PASS +15.1 / +44.4 / +93.9 EUR/yr; FAIL +2.2 / +11.9 / +29.3; carry mean x 0.41 (the 3.9-month half-life over a year) -6.5 / -9.9 / -13.8. The sleeve stays at 3.3-4.0% throughout.
- **R800 trend sleeve: not run** (time). This deviates from the PREREG wording, which named it as optional.

## Not checked
- The account paths use hourly closes, not hourly highs and lows, so the excursions are understated within each hour.
- The basis between Kraken and HL closes is not checked against the venues' marks.
- The 297 days contain no crash day; the conditional EVT fits use 30 exceedances.
- The 3.9-month decay of the Kraken part is not applied (see the review).
- The allocator's CARRY_KHL tail is still the one-direction basket's. Wiring M1103's netted tail in would change the
  v2 defaults, so it is proposed, not done.
- Rows at or after 2026-10-01 were never parsed; nothing places orders.

## Note added by the orchestrator (2026-12-23): the account paths are zero-filled before 2026-06-01
ALLOCATOR4 found the bug (`docs/reviews/allocator_v4_20261223.md`). `scripts/run_x_sizing.py` (lines 128 and 131)
reindexes the hourly candles with `ffill().bfill()`, but its candle inputs (`data/tail_evt_20261222`, Kraken trade and
HL 1h) start in 2026-06. `results/accounts_daily.csv` therefore shows zero account moves on 175 of its 297 days
(2025-12-08..2026-05-31). Every account-path statistic above was computed with those artificial zeros: the daily sd,
the p99 adverse excursion, the near-liquidation counts, transfers a year and the Kelly step's per-side jumps. Their
daily exceedance frequencies are diluted by about 297/122.

On the 122 priced days, allocator v4 puts the Hyperliquid account's liquidation at 2x in about 1.7% of years instead of
0.6%. This lane's frozen files stay as they are. A corrected SIZING needs a new lane with hourly candles from
2025-12 (rows before 2026-10-01). Until then, read this lane's tail and leverage numbers as understated. The
allocator's numbers are fitted on priced days only (`--tail-fit priced`, M1315).
