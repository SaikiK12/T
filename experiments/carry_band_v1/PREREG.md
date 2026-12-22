# R565 carry_band_v1: thresholds computed from costs and dynamics, against the fixed 5% / 2.5% rule

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22, before any run on the test windows; rewritten the
same day after the critic (`docs/reviews/room_20261222/critic_r565.md`, 24 points, answers in section 11). Register row
CEQ1 (`docs/reviews/open_questions.md`), rung o of `docs/methods/carry.md`. Two trials.

## 1. The question
The lab's carry book (R275) ranks pairs by a flat 14-day mean of the funding gap, enters at 5% a year and leaves at
2.5%. Its replications kept that rule; of the 93 carry tests, 75 use realized funding (`docs/methods/carry.md` section
4). Does a rule whose signal speed, slot price and two thresholds are **computed** from the pair's own past earn more,
net of costs?

## 2. What the lab already knows
- R275's grid had lookbacks of 1, 3, 7 and 14 days, on pairs of venues that all have an interest term. At 5% and 20
  slots, 14 days was best at 3x costs in all seven sets, and 1 to 3 days lost most of it to turnover
  (`experiments/xfund_v1/results/strategies.csv`). It kept the exit at half the entry, so a fast signal had to churn.
- R275's rule is itself a two-threshold band, set by hand. S1 compared entry 10% (exit 5%) with 5% (2.5%): no
  difference (the run is not in the repo). The ratio of the two was never moved, and no round computed them.
- R531's meta-label filter on the same candidates failed. R533 could not tell the floor from the venue's identity.
- The paper used here was already in the lab: `docs/archive/PRIMARY_EQUATIONS.md:127` (2026-10) read its sections 2
  and 3 and wrote "later OU/cube-root excerpts not adopted". Nothing was run from it.
- **Development read, Kraken + Binance only, days before 2026-05-01** (`dev_kraken_binance.txt`): 75 days from
  2026-02-15, fixed rule 7.12 bp a day at 2x costs, computed rule 10.40, one day late 8.97. The paired difference has a
  Newey-West t of 1.13, and its first 15 days make all of it (+15.2 bp a day, then +4.7, −0.7, −1.5, −1.3). An
  exploration on the same days tried about 60 combinations of speed and thresholds by hand (from memory, no file), so
  these days are left out of the decision. The variances and autocovariances of that pair's gaps
  over the whole window to 2026-09-30 were printed once before the split was chosen; no return was.
- **Read after the design and before the freeze:** Kiro's R600 (`kiro/campaign-1`, `a_wfcarry_v1`), a walk-forward
  choice of pairs and lookbacks of 7, 14 and 30 days (its `FINDINGS.md`, first table, 2x costs). Its lead book, L30 K10,
  fell from +16.3% a year on 2021 to August 2026 to −2.9% on September to November 2026; L14 K10 made +16.1% there. It says nothing on thresholds, and no rule here was changed after it.

## 3. The mechanism and the formula
- **State.** A pair's daily gap y (short venue's funding minus long venue's, bp a day) is a persistent part x plus
  noise. The signal m is the exponential mean of y at the steady Kalman gain of (rho, var x, var noise), fitted on the
  pooled autocovariances about zero of lags 1 to 14. A coin's lasting mean belongs to x, because the book earns it.
  With rho below 1 the plain exponential mean is not the optimal filter; the thresholds are fitted on m itself, as an
  AR(1), so the rule stays consistent with the signal it uses. The gain has a hand-set floor at the 30-day span
  (2/31 = 0.065); the development fits were at 0.33 to 0.42, and `fits.csv.gz` shows any fit at the floor.
- **Zero mean.** The AR(1) has no intercept and the solver's state reverts to zero. So the thresholds are those of an
  average coin around zero; a coin with a lasting gap keeps a signal above them and stays held longer than its own
  mean would justify. This is a known bias of the rung, kept.
- **Costs.** Opening or closing a pair costs Gamma = 28 bp of one leg's notional (two legs at 14 bp, 2x costs).
- **Rule.** The marginal value of holding one unit is the fixed point g(s) = s − h + E[clip(g(s'), −Gamma, Gamma)];
  enter where g = Gamma, leave where g = −Gamma. Source: de Lataillade, Deremble, Potters and Bouchaud 2012, arXiv
  1203.5957, equations 4 and 5 (sections 1 to 4 and the discrete and continuous limits, read 2026-12-21); their case has h = 0 and a zero mean. The thresholds come from the
  numerical fixed point. The closed forms (their eq. 12, and the cube root (1.5 Gamma beta²)^(1/3) of eq. 13) serve
  only to check the solver, with a long simulated path and with a slot price.
- **Slot price.** With 20 slots the hurdle h is the price of a slot: the largest h of a grid from 0 to 40 at which the
  thresholds still fill the slots on average over the fitting window. If even h = 0 leaves slots empty, h = 0. The
  search goes up from 0 and stops at the first h that leaves slots empty, so it assumes that fewer pairs are held as h
  rises; h = 40 in `fits.csv.gz` means that the grid's end was reached.
- **Large gaps.** The autocovariances see each daily gap clipped at 60 bp, and the AR(1) of m leaves out the days where
  |m| is 60 bp or more, so that one coin does not set the speed for all. The slot price and the live signal see
  unclipped values: candidates are ranked by size, as in the base book.
- **Who pays, and the barrier:** unchanged from the base book (leverage demand on venues with different funding rules;
  capital on two venues). This lane adds no payer. It asks whether the harvest is wasted.
- **Assumed:** Gaussian innovations; one (rho, beta) for all the coins of a pair. The gaps are heavier-tailed, so the
  computed exit is too patient for some coins and too quick for others.

## 4. The two books (`scripts/run_carry_band.py`, engine `lab/xfund_v2.py`)
- **Fixed:** R275's rule, L14d, 5%, K20.
- **Band:** fitted on the first day with 60 days of gaps and five eligible coins, then on the first day of each month,
  on the trailing 180 days of the coins eligible that day. If a month's fit fails, the last parameters stay until the
  next month; `fits.csv.gz` lists every fit. Enter when |m| >= b, widest first, into free slots; leave when the held
  side's m <= a.
- Dead legs, blowouts, freshness and the identity guard are the base book's. The base engine closes a leg on the first
  day of its final silence, which takes hindsight; both books share it, so it flatters both levels, not the contrast.
- Coins delisted inside a fitting window are not in that fit. That is causal, and leaves out what delisting does.
- Both books start on the band book's first fit day. The daily net is the engine's: price and funding per day minus
  costs, over 40 units of leg notional (both legs posted at 1x).
- **Reported, not decided:** `late`, the band book acting one day after its signal.

## 5. Data
- R525's spec (`experiments/gap_breadth_v1/spec.toml`) refetched 2026-12-22, days 2021-01-01 to 2026-09-30.
- **Coins:** `symbols.csv` in this folder, the 203 of R525's 882 keys that Kraken, Bitfinex or Deribit also lists. So
  the pairs without Kraken are tested on coins that a floorless venue lists too, not on every small coin.
- Kraken serves one year of funding, so its pairs start in December 2025. **Bitfinex is left out:** its fetch takes
  about ten hours. It is the natural replication if this passes.
- No file holds a row at or after 2026-10-01 00:00 UTC (Deribit's boundary rows were cut on 2026-12-22), and the runner
  refuses to start otherwise. So the last day lacks its midnight settlement, for both books. No sealed window is touched.
- `results/inputs.csv` lists every input file with its hash, its last time and whether it is present; `decision.json`
  names the coins whose file is missing, and every pair left out with its reason.

## 6. The decision (`decide()`, both trials at 2x costs)
- **T1, Kraken pairs** (Kraken with Binance, Gate, Hyperliquid, KuCoin): equal-weight mean of (band minus fixed) net a
  day, 2026-05-01 to 2026-09-30, five months.
- **T2, the other pairs** (Deribit with the same four, and the six pairs among those four): the same contrast on every
  day from each pair's first fit day.
- The t clusters days by calendar month, against Student's 97.5% point with months − 1 degrees of freedom. T2's first,
  partial month counts as a month; the same t on full months only is reported beside it.
- **Seen before:** the fixed book on every pair and day, and the band rule on Kraken + Binance before 2026-05-01. The six
  T2 pairs with Binance share its funding with that development pair. So T2 is also reported on the days from 2026-05-01
  and on the five pairs without Binance; neither decides.
- In this order: **HARM** when T2's t <= −critical. **PASS** when T2's t >= critical and T1's mean is above 0.
  Otherwise **NULL**. A pair with no fit is left out and named; under three Kraken pairs or eight others the verdict is
  INCOMPLETE.
- **What a PASS buys:** a forward paper lane of the band rule beside R509 on Kraken + Hyperliquid, nothing else. No
  stake, ticket or live rule changes on this result: both windows were already read for the fixed book.
- **What a NULL closes:** this rung (one AR(1) per pair, monthly fit, 2x costs), not coin-level dynamics, the premium
  split (CEQ2) or replacement of a held pair by a wider one.

## 7. Break-even, supply, power
- **Break-even.** A trade costs 56 bp at 2x (four legs). In development a band trade lasted about 16 days (20 slots,
  94 trades in 75 days), so it must earn 3.5 bp a day while held; it enters at 10 to 11 bp a day.
- **Supply.** About 460 band trades a year on one pair against 300 for the fixed rule (development pace).
- **Power** (`power_sim.py`, through `decide()`): 700 runs a case, seed 1000 × share + 565. Daily noise is
  Student t(5) with an assumed sd of 20 bp on T1 and 5 bp on T2, one series for the mean of each set, 5 and 51 months
  (T2's real start depends on the first fits; the critical value moves from 2.01 to 2.00 at 69 months), with one shock
  common to each month and another to each quarter. The column heads are the true gains in bp a day.

  | Share of the variance in each shock | No effect: PASS / HARM | T1 +1.6, T2 +0.5 bp a day | T1 +3.2, T2 +1.0 |
  |---:|---:|---:|---:|
  | 2% | 2.6% / 4.9% | 52% | 88% |
  | 5% | 1.7% / 7.0% | 30% | 74% |
  | 15% | 3.3% / 7.3% | 20% | 45% |

  In development, 15-day blocks share about 3.5% of the variance (`dev_kraken_binance.txt`; five blocks). **Blind zones:** a true
  gain of 0.5 bp a day on T2 is missed about two times in three, so a NULL does not say the effect is zero; HARM's
  false-alarm rate is 5 to 7%, not 2.5%, with such monthly and quarterly shocks; T1 alone decides nothing, because five months
  of a 20 bp series cannot tell +3 from 0.

## 8. Forecast (written before the run; `registry/forecasts.csv` F505, F506, F508)
- **P(PASS) 0.27** (F508; replaces F504's 0.36, which used the wrong power cell). Prior on the true gains (T1, T2) in bp a
  day, with the 5% row's power: (+3.2, +1.0) 0.20 × 0.74; (+1.6, +0.5) 0.25 × 0.30; (+1.6, +0.25) 0.20 × 0.15; no gain or
  a loss 0.35 × 0.02. Sum 0.26. The family passes 55%, but the refinements of this book read here did not (S1, R531), so
  the prior stays below the family's.
- **HARM: 0.08** (F505): no effect 0.20 × 0.07, a loss of 0.5 bp a day 0.15 × 0.30 (the mirror of the table), the rest
  near zero: 0.06, rounded up for the zero-mean bias above.
- T1 mean above 0: 0.68 (F506): between the 0.66 simulated at +1.6, half the development gain, and 0.79 at +3.2. That window was already read for the fixed book, never for the band.

## 9. Pre-mortem: it failed because…
1. the pooled fit sees Kraken's wild coins and sets thresholds so wide that ordinary coins never trade;
2. fast signals enter just before the basis moves against the pair (adverse price P&L eats the extra funding);
3. on pairs with an interest term on both sides the gaps are small, the slot price is zero, and a negative exit level
   keeps pairs that pay the wrong way;
4. the gain sits in three or four coins with extreme funding that cannot be traded in size;
5. the monthly fit lags a change of regime (the 2024 and 2026 compressions).

Each is read off the output: thresholds by month (`fits.csv.gz`), price against funding, the coin table, by year.

## 10. What will be written whatever the result (`decision.json`)
For each set of pairs (Kraken; the others; the others from 2026-05-01; the others without Binance): the contrast at 1x,
2x and 3x, in time and one day late, by year and by pair; each book's net, sd, skew, share of days up, worst day, worst
and best month and the best month's share; funding, gross, legs traded and pairs held a day; what each coin adds to the
2x difference, the difference without the first and the first three coins (slots not refilled), and what trades entered
before the window add.

## 11. Answers to the critic
- **Accepted and fixed in code or text:** 1 (coin list), 2 (five months, 153 days), 3 (the simulation shared 1.2% of
  the variance by month, not 15%), 5, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 22. The t now clusters by month.
- **4, in part.** The signal stays uncentred: the lasting mean is income. The estimate of the speed now uses moments
  about zero, so that both use the same state. In development it changed 10.32 into 10.40 bp a day at 2x.
- **6, 12, 21, 23: kept and stated** (sections 3 and 4).
- **Second critic, on the text and code above** (`docs/reviews/room_20261222/critic2_r565.md`, 20 points): the six that
  blocked the freeze are fixed (Deribit rows at 10-01, the forecast's arithmetic, the clip's wording, the gain's floor, the
  input list, a failing pair that would have lost the run), and so are 7 to 18 and 20. Point 19 (a compiled cache under
  `lab/__pycache__`, ignored by git) is left. No decision rule changed after either critic, except the clustering of the t.
