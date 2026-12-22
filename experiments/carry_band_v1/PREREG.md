# R565 carry_band_v1: thresholds computed from costs and dynamics, against the fixed 5% / 2.5% rule

**Status: DRAFT until `PREREG.sha256` exists.** Written 2026-12-22, before any run on the test windows. Register rows
CEQ1 (`docs/reviews/open_questions.md`) and rung n of `docs/methods/carry.md`. Two trials.

## 1. The question
The lab's carry book (R275) ranks pairs by a flat 14-day mean of the funding gap, enters at 5% a year and leaves at
2.5%. Every later round kept that rule (`docs/methods/carry.md` section 4: 75 of 93 tests use realized funding as is).
Does a rule whose signal speed, slot price and two thresholds are **computed** from the pair's own past earn more, net
of costs?

## 2. What the lab already knows
- R275's grid had lookbacks of 1, 3, 7 and 14 days, on pairs of venues that all have an interest term. At 5% and 20
  slots, 14 days was best at 3x costs in all seven sets, and 1 to 3 days lost most of it to turnover
  (`experiments/xfund_v1/results/strategies.csv`). It kept the exit at half the entry, so a fast signal had to churn.
- S1 compared entry 10% (exit 5%) with 5% (2.5%): no difference. The ratio of the two was never moved.
- R531's meta-label filter on the same candidates failed. R533 could not tell the floor from the venue's identity.
- No round used a filter, a no-trade band or an optimal threshold (searches of 2026-12-22: "threshold", "Ornstein",
  "half-life").
- **Development read, 2026-12-22, Kraken + Binance only, days before 2026-05-01** (`scripts/run_carry_band.py dev`):
  75 days from 2026-02-15, fixed rule 7.12 bp a day at 2x costs, computed rule 10.32; difference +3.2, NW t 1.1. An
  earlier exploration on the same days tried about 60 combinations of speed and thresholds by hand; that is why these
  days are left out of the decision. The moments of the full window to 2026-09-30 were printed once for that pair
  (variances only, no return), before the split was chosen.

## 3. The mechanism and the formula
- **State.** A pair's daily gap y (short venue's funding minus long venue's, bp a day) is a persistent part x, an
  AR(1), plus noise e: y = x + e. The best linear estimate of x is an exponentially weighted mean whose gain is the
  steady Kalman gain of (rho, var x, var e), fitted on the pooled autocovariances of lags 1 to 14.
- **Costs.** Opening or closing a pair costs Gamma = 28 bp of one leg's notional (two legs at 14 bp, 2x costs).
- **Rule.** The marginal value of holding one unit is the fixed point g(s) = s − h + E[clip(g(s'), −Gamma, Gamma)];
  enter where g = Gamma, leave where g = −Gamma. Source: de Lataillade, Deremble, Potters and Bouchaud 2012, arXiv
  1203.5957, equations 4 and 5, read in full; their case has h = 0 and a zero mean. Closed form for small costs:
  half-band (1.5 Gamma beta²)^(1/3) (their eq. 13), a no-trade band around the hurdle. `lab/carry_band.py` is tested
  against eq. 12 and 13, the white-noise case, a long simulated path and the discrete-step correction.
- **Slot price.** With 20 slots the hurdle h is the price of a slot: the largest h at which the thresholds still fill
  the slots on average over the fitting window (a Lagrange multiplier for the slot constraint).
- **Who pays, and the barrier:** unchanged from the base book (leverage demand on venues with different funding rules;
  capital on two venues). This lane adds no payer. It asks whether the harvest is wasted.
- **Assumed:** Gaussian innovations; one (rho, beta) for all the coins of a pair; a zero long-run mean for each coin.
  The gaps are heavier-tailed and some coins have a persistent mean, so the computed exit is too patient for some
  coins and too quick for others.

## 4. The two books (`scripts/run_carry_band.py`, engine `lab/xfund_v2.py`)
- **Fixed:** R275's rule, L14d, 5%, K20.
- **Band:** refit on the first day with 60 days of gaps, then on the first day of each month, on the trailing 180 days
  of the coins eligible that day. Enter when |m| >= b, widest first, into free slots; leave when the held side's m <= a.
  Dead legs, blowouts, freshness and the identity guard are the base book's.
- Both books start on the band book's first fit day. The daily net is the engine's: price and funding per day minus
  costs, over 40 units of leg notional (both legs posted at 1x).
- **Reported, not decided:** `late`, the band book acting one day after its signal.

## 5. Data
- R525's spec (`experiments/gap_breadth_v1/spec.toml`), 2021-01-01 to 2026-09-30, refetched 2026-12-22. Coins: the
  keys of its `symbols.csv` that Kraken, Bitfinex or Deribit also lists (203 of 882), for every pair.
- Kraken serves one year of funding, so its pairs start in December 2025. **Bitfinex is left out:** its fetch takes
  about ten hours. It is the natural replication if this passes.
- Rows at or after 2026-10-01 are in no file the runner reads. No sealed window is touched.

## 6. The decision (`decide()`, both trials at 2x costs)
- **T1, Kraken pairs** (Kraken with Binance, Gate, Hyperliquid, KuCoin): equal-weight mean of (band minus fixed) net a
  day, 2026-05-01 to 2026-09-29.
- **T2, the other pairs** (Deribit with the same four, and the six pairs among those four): the same contrast on every
  day after each pair's first fit.
- Newey-West t with 20 lags. **PASS:** one has t >= 2.5 and the other a mean above 0. **HARM:** either has t <= −2.5.
  Otherwise **NULL**.
- **What a PASS buys:** a forward paper lane of the band rule beside R509 on Kraken + Hyperliquid, nothing else. No
  stake, ticket or live rule changes on this result: both windows were already read for the fixed book.
- **What a NULL closes:** this rung (one AR(1) per pair, monthly fit, 2x costs), not coin-level dynamics, the premium
  split (CEQ2) or replacement of a held pair by a wider one.

## 7. Power and false alarms (`power_sim.py`, through `decide()`, 200 runs a case)
Daily noise 20 bp for T1 (measured in development: 22 for one pair) and 5 bp for T2 (**assumed**), t(5) tails, 15% of
the variance shared within a calendar month.

| Effect, bp a day (T1, T2) | PASS | HARM |
|---|---|---|
| 0, 0 | 0.03 | 0.04 |
| 3.2, 0.5 | 0.94 | 0.00 |
| 1.6, 0.5 | 0.74 | 0.01 |
| 1.6, 0.25 | 0.40 | 0.01 |
| 3.2, 0 | 0.24 | 0.01 |
| 0, 0.5 | 0.46 | 0.04 |

T1 alone is weak (t >= 2 in 23% to 60% of runs): the decision rests on T2, with T1's sign as the condition.
**Blind zone:** a gain that exists only on Kraken pairs is missed three times in four.

## 8. Forecast (written before the run; `registry/forecasts.csv` F504 to F506)
- Family: carry 55% of decided tests, but refinements of this same book are 0 for 2 (S1, R531). Prior that the rule
  adds at least 0.5 bp a day on T2: 0.45. P(PASS) = 0.45 × 0.74 + 0.55 × 0.05 = **0.36**. P(HARM) 0.08.
- T1 mean above 0: 0.68.

## 9. Pre-mortem: it failed because…
1. the pooled fit sees Kraken's wild coins and sets thresholds so wide that ordinary coins never trade;
2. fast signals enter just before the basis moves against the pair (adverse price P&L eats the extra funding);
3. on pairs with an interest term on both sides the gaps are small, the slot price is zero, and a negative exit level
   keeps pairs that pay the wrong way;
4. the gain sits in three or four coins with extreme funding that cannot be traded in size;
5. the monthly fit lags a change of regime (the 2024 and 2026 compressions).

Each is read off the output: thresholds by month (`fits.csv`), price against funding, the largest coin's share, by year.

## 10. What will be written whatever the result
By-year table; 1x, 2x, 3x; the late book; price and funding parts; top coin's share of the difference and the result
without it; turnover; what could invalidate it.
