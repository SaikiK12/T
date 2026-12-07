# FINDINGS: stockperp_gap_v1 (R547). FAIL: the Kraken-xyz stock funding gap changed sign in July 2026

**Verdict: FAIL** (gate 1, Kraken's reserved sample, batch 1 of 4; one run on 2026-12-07, PREREG frozen a3c1c4f5).
The book short Kraken and long trade.xyz on the nine reserved stocks earned **0.41 bp a day at 1x** on full
capital: 0.08 € a day on 2,000 €. That is below cash (1.13 bp) and the stake's break-even (1.52 bp,
`docs/reviews/yields_20261203.md:10`). The window is reserved, never read before (2026-03-31..11-15). 52% of days
were positive, and the worst month was June (−3.09 bp a day). Its NW t is 0.72 (p 0.235), a 95% interval of about
−0.7 to +1.5 bp a day. The leave-two-out mean is negative. **TSLA alone makes 0.38 of the 0.41; without it the book
made +0.02.** The funding gap it harvests ran the other way from February to
June: Kraken's stock longs paid **less** than xyz's, then **more** from July.

## Numbers (`results/report.json`, `books["reserved_stocks/C1_fixed"]` unless named)
| Quantity | Value |
|---|---|
| Book days (first held 2026-03-31 → 2026-11-15) | 230 |
| Mean daily net, 1x / 2x / 3x (bp of capital) | **0.41** / 0.28 / 0.14 |
| The same in %/yr at 1x | 1.48 |
| NW t (lag 10), one-sided p | 0.72, 0.235 |
| Block-bootstrap p (reported) / 5-day iid t (reported) | 0.243 / 0.81 |
| Trimmed mean, 10 days off each side (GATES) | +0.72 |
| Leave-two-out mean (TSLA, GOOGL removed) | **−0.11** |
| Checks: p ≤ 0.05 / 2x > 0 / trimmed > 0 / leave-two-out > 0 | no / yes / yes / no |
| Capital in use; net on capital in use | 0.70; 0.58 bp a day |
| Daily sd; lag-1 autocorrelation | 9.7 bp; −0.22 |
| Max drawdown; share of positive days | −1.93%; 52% |
| Trades (one round trip per pair, all closed at the end); unobserved pair-days | 9; 9 |
| Funding over the nine trades / price legs (`results/trades_reserved_stocks_C1_fixed.csv`) | +23.61% / −1.41% of a slot |
| Level check (`level_log_ratio`): the nine stocks within | ±0.3% |
| Cadence (`cadence_share`), lowest over the decided pairs | 0.99 |

**By month** (`by_month_bp_per_day`; sums from `results/daily.csv`, bp of capital):

| Month | bp a day | Month's sum |
|---|---|---|
| 2026-03 (one day) | −3.79 | −3.8 |
| 2026-04 | −1.20 | −36.0 |
| 2026-05 | +0.13 | +4.1 |
| 2026-06 | −3.09 | −92.7 |
| 2026-07 | +1.85 | +57.3 |
| 2026-08 | +2.28 | +70.5 |
| 2026-09 | +2.08 | +62.5 |
| 2026-10 | +0.99 | +30.8 |
| 2026-11 (to 15th) | +0.04 | +0.6 |
| **Total** | 0.41 | **+93.3** |

August alone is 76% of the total. Split at July 1 (post hoc, not a test): −1.40 bp a day over 92 days, then
+1.61 over 138.

**The gap, xyz − Kraken, %/yr, mean over the stocks held that month** (`funding_gap_by_month["reserved_stocks"]`):

| Month | Gap (%/yr) | Pairs |
|---|---|---|
| Feb | +24.4 | 6 |
| Mar | +56.7 | 6 |
| Apr | +18.7 | 6 |
| May | −1.2 | 6 |
| Jun | +24.3 | 6 |
| Jul | −20.1 | 6 |
| Aug | −28.4 | 9 |
| Sep | −14.2 | 9 |
| Oct | −6.6 | 9 |
| Nov | −10.1 | 9 |

A positive gap means xyz's longs paid more. Until June that was the crypto design direction (R507/R508), the side of
the first draft.

**Per pair over the window** (`funding_gap_pct_yr`, %/yr): gap (Kraken longs paid; xyz longs paid; days; share of
days Kraken paid more):

| Pair | Gap | Kraken longs paid | xyz longs paid | Days | Kraken paid more |
|---|---|---|---|---|---|
| TSLA | −14.6 | 19.2 | 4.6 | 283 | 0.65 |
| NVDA | +0.6 | 8.7 | 9.3 | 283 | 0.51 |
| HOOD | −3.9 | 14.0 | 10.1 | 283 | 0.48 |
| GOOGL | −0.2 | 9.4 | 9.2 | 283 | 0.48 |
| CRCL | **+54.7** | **−43.4** | 11.3 | 283 | 0.41 |
| AAPL | −1.9 | 2.7 | 0.9 | 283 | 0.66 |
| AMZN | −31.3 | 37.0 | 5.7 | 103 | 0.83 |
| COIN | −20.7 | 28.4 | 7.8 | 103 | 0.65 |
| META | −14.0 | 21.2 | 7.2 | 103 | 0.72 |

Mean of the nine: **−3.5%/yr** (`contrast_pct_yr.stocks_mean_gap`).

- **CRCL carried the loss.** Kraken's CRCL shorts paid its longs 43.4%/yr. 189 settlements above 20 times its median
  |rate| make 98.5% of its funding sum (`kraken_spikes`). The book's CRCL leg lost 21.2% of a slot on funding
  (−0.57 bp a day of the book).
- **The other eight pairs each added** +0.04 to +0.38 bp a day (`by_coin_bp_per_day`). TSLA's +0.38 was the largest.
- **C1 without spikes** (reported, `reserved_stocks/C1_nospike`): 0.67 bp a day, t 1.52 (p 0.065), 2x +0.54, 3x
  +0.41, leave-two-out +0.20. Not a PASS either (p > 0.05). Spikes removed are not a tradable rule.
- **R275's book** (`reserved_stocks/C2_r275`, reported): 0.25 bp a day at 1x, t 1.47, 2x −0.14, 3x −0.53, on 27% of
  capital. It went short Kraken in 63% of its trades and lost at 2x costs.
- **Reported sets:**
  - All reserved pairs that passed the level check, so the nine stocks with copper and EUR (`reserved_all/C1_fixed`):
    0.10 bp a day, t 0.22. GOLD_GLD was dropped by the level check (log ratio −2.39, a GLD token against gold).
  - **EUR:** Kraken's EUR longs paid 31.4%/yr against xyz's 3.1, a gap of −28.2. 584 spike settlements make 80% of
    Kraken's EUR sum. The EUR book never held a day (the eligibility guard never held; not diagnosed).
  - **The open set** reproduced the pilot (0.47 bp a day, t 2.15).

## Forecasts resolved (`registry/forecasts.csv`)
| Forecast | Prediction | Outcome | Result |
|---|---|---|---|
| F127 | P(C1 PASS) 0.35 | FAIL | 0 (Brier 0.123) |
| F128 | Mean gap in [−30, −5] (0.55) | −3.5 | 0 (Brier 0.303) |
| F129 | EUR's gap above the stocks' mean (0.75) | −28.2 against −3.5 | 0 (Brier 0.563) |

The prediction "C1's 1x mean 0.3-1.2 bp a day" held (0.41), but its forecast was not registered.

## What it means
- **The gap's sign changed during the window** (measured, table above): positive (xyz's longs paid more) in
  February-April and June, about zero in May, negative from July to November.
- **Why, not measured.** Kraken passes its premium through whole, so a hypothesis is that its stock-perp funding
  follows who crowds its book (demand), and that the crowd turned long in July. The per-pair gaps above are
  full-window means, so they do not show which names led the change.
- **The open set could not see the first months.** Its names were listed on Kraken from July on, so the pilot
  measured the second half only, and fixed a sign that the reserved window contradicted in February-June.
- **A fixed side is a bet on one phase.** On the funding gap alone (gross, hypothesis), the first draft's side (long
  Kraken) would have collected until June and the frozen side from July. Neither was tested on its own phase.
- **The sign-following book (R275) earned 0.25 bp a day at 1x and lost at 2x costs.**

## What did not pass, and what stays open
- **Not passed:** the fixed book short Kraken and long xyz on the nine reserved stocks, 2026-03..11. The test had
  low power at smaller effects: the PREREG gives P(PASS) 0.31 at half the open-set level. The reserved window is now
  seen data, so a further test of this question needs forward days.
- **Open, with the route that could flip it:**
  - **A sign-following book at lower cost.** Maker legs on Kraken and xyz (Kraken's maker fee assumed 2 bp, not
    checked on its page), and a longer lookback so the side changes less often. Data: forward only. Value: R275 at
    1x was 0.25 bp a day with taker costs assumed at 15 bp.
  - **The cause of the July change.** Candidates (unverified): wider regional access to Kraken's xStocks perps, a
    leverage change, or retail demand following the stock market. Kraken's announcements and open interest by month
    would tell.
  - **The cheapest long leg.** Lighter (zero fees) and xyz charged 5-8%/yr in 2026; the other HIP-3 deployers'
    stock perps stopped trading in June-July (`docs/reviews/room_20261207/stock_funding_census.md`).
- **Owner's reach:** Kraken's xStocks product page excludes the EEA (reader 1e). Unsettled, and it would bind before
  any money.

## What could invalidate this
- **Costs are assumed** (15 bp a leg-side at 1x). The verdict does not hinge on them: the 1x p is 0.235.
- **CRCL's spikes** may be corporate events (Circle's listing, borrow squeezes) that Kraken booked through funding.
  Even without spikes the book does not pass (p 0.065).
- **The window** is one 230-day stretch with one break. A second break forward would change any sign-following rule's
  value.
- **Dividends.** The short Kraken leg pays them through funding; whether xyz credits its longs is not known. On these
  names that is at most about 0.2%/yr of the book (assumed).
- **The venue rules** (Kraken's premium-only funding, xyz's half floor and its c) come from the reader's WebFetch
  summaries, not from quoted lines checked byte by byte.
- **One name carries the mean.** Without TSLA the book made +0.02 bp a day.
- **Weakest link:** the EUR control never ran (no day held), so Kraken's FX premium is known from funding only.
