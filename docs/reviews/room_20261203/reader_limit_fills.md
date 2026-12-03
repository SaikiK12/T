# Reader report: Lo, MacKinlay and Zhang (2002) on limit-order executions, mapped to R513

Room 20261203, reader `reader_limit_fills`. One paper read in full from the NBER legal copy, the lab's R513 and R498 files read, and R513's rows described with a read-only script.

Citation convention: "PDF p.N [printed p.M]". PDF p.1 is the title page. The PDF has no text layer (66 CCITT-scanned pages, no OCR installed), so every quote was transcribed by eye from 150-dpi renders. Digits and punctuation are checked by eye only; a second read of Tables 8, 9 and 11 is advisable.

## What I read

| Source | Legal URL | Pages read |
|---|---|---|
| Lo, MacKinlay, Zhang, "Econometric Models of Limit-Order Executions", NBER WP 6257 (Nov 1997) | abstract https://www.nber.org/papers/w6257 ; PDF https://www.nber.org/system/files/working_papers/w6257/w6257.pdf | PDF p.1-56 (text pp.1-33, references, Tables 1-11, Figure 1). Figures 2-8 (PDF p.57-66) not read. |
| JFE 65 (2002) published version | no legal copy found (paywalled) | not read |
| `experiments/passive_kraken_v1/FINDINGS.md` (R513) | local | all 73 lines |
| `experiments/passive_kraken_v1/PREREG.md` (R513) | local | all 107 lines |
| `experiments/gatefill_fwd/FINDINGS.md` (R498) | local | all 93 lines |
| `experiments/passive_kraken_v1/results/rows.parquet` | local | loaded with `/home/user/T/.venv/bin/python -I` |
| `scripts/run_passive_kraken.py` (fill rule) | local | lines 8-22 and 160-195 |

Scratch (not in the repo): `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203b/reader_limit_fills/` holds `lo_w6257.pdf`, `corpus/nber_abstract.txt`, the page renders `pg-01.png` to `pg-56.png`, and `r513_check.py`.

## Summary

- The paper fits survival models (generalized-gamma accelerated failure time, and Cox) to time-to-first-fill and time-to-completion for 375,998 ITG limit orders on the 100 largest S&P 500 stocks, Aug 1994 to Aug 1995. The distance of the limit from the quote midpoint is the dominant covariate.
- Hypothetical executions, from first-passage times or from transaction prints, are judged "very poor proxies" for actual executions (abstract, PDF p.3). Their error runs toward fills that come too early.
- R513's conservative rule (a print strictly through the limit) is a sound queue check for a fill. R513 still never measures a real fill, so the paper's central test cannot be run on it. At H = 6 h the break-even fill rate is 82.2% against 85.2% observed (section B).
- The paper is silent on the price drift of unfilled orders. It treats them as censored and says they carry information (section C).

---

## A. Answers 1-3

### A1. Their model (PDF p.23-p.31 [19-27]; Tables 8-9 at PDF p.49-50)

- **Data and sample.** "limit orders for the 100 largest stocks in the S&P 500 Index from August 1994 to August 1995" (PDF p.6 [2]). Pure sell orders only: "Hereafter, by 'sell order' we shall mean pure sell orders only." (PDF p.9 [5]).
- **Survival object.** Four models: buy and sell, each for time-to-first-fill and time-to-completion (PDF p.27 [23]: "we estimate four separate models in all").
- **Censoring.** Cancellations and corrections are censored: "We assume that we know which observations have been censored (limit-order cancellations and corrections are reported)" (PDF p.20 [16]).
- **Family.** "We choose the generalized gamma distribution, which nests a number of other distributions as special cases." (PDF p.20 [16]). Accelerated failure time form: "T = e^{X'β} T_0" (PDF p.22 [18]). Reparameterization κ = 1/ν², p = ν/σ (PDF p.28 [24]). Benchmark: Cox proportional hazard with hazard h_0(t)e^{-X'β} (PDF p.22 [18], eq. 4.7; estimates in Table 9). The Weibull and exponential are "strongly rejected" (PDF p.29 [25]). The paper reads positive β as longer expected time in both models: "the signs of the parameters for the two models do have the same interpretations for the expected execution time" (PDF p.31 [27]).
- **Covariates**, all "measured at the time of submission" (PDF p.23 [19]):
  - MQLP = P_q - P_l, "the distance the limit-buy price is away from the current quote midpoint" (PDF p.24 [20]).
  - BSID, the side of the prior trade.
  - MKD1 and MKD2, depth ahead of the order and on the opposite side, both piecewise in the limit price relative to the bid or offer. MKD1 is zero when P_l > P_b (formula, PDF p.24 [20]).
  - MKD1X, an interaction of distance and MKD1.
  - SZSD, log limit size times distance from the offer (buy) or bid (sell); it is the only term with limit size.
  - STKV (trades in last half hour over trades in last hour) and TURN (log trades in last hour), short-run activity and volatility proxies.
  - LSO, LPR, LVO: stock-level log shares outstanding, price and volume, updated monthly.
  - **No explicit bid-ask spread regressor appears.** The abstract names "the bid/offer spread" (PDF p.3), so inference: the spread enters only through the piecewise bid and offer terms.

**Table 8, accelerated-failure-time (generalized gamma), buy and sell, time to first fill** (PDF p.49 [Table 8]). Positive coefficient = longer expected time.

| Covariate | Buy: estimate (SE) | Sell: estimate (SE) | Paper's reading |
|---|---|---|---|
| MQLP (distance from quote mid) | 8.989 (0.046), z 197.2 | -13.674 (0.161), z -85.0 | "the larger of the gap between the quote-mid-price and the limit-buy price the longer the expected time-to-execution" (PDF p.28 [24]) |
| BSID (prior trade side) | -5.613 (0.076) | 6.852 (0.154) | see D4 (text and table disagree on the buy sign) |
| MKD1 (depth ahead) | 0.641 (0.005) | 0.476 (0.008) | "consistent with the expected time-to-execution increasing with the order size" (PDF p.28-29 [24-25]) |
| MKD1X | -0.920 (0.012) | 0.903 (0.058) | nonlinear depth term |
| MKD2 (opposite-side depth) | -0.353 (0.005) | -0.171 (0.008) | "the greater the depth of the opposite side ... the shorter of the expected time" (PDF p.29 [25]) |
| SZSD (size x distance) | -0.015 (0.005) | 0.091 (0.007) | "not large in magnitude" (PDF p.29 [25]) |
| STKV | -0.414 (0.052) | -0.563 (0.080) | "shorter time-to-execution is expected when market conditions are more active and volatile" (PDF p.29 [25]) |
| TURN | -0.252 (0.012) | -0.331 (0.018) | same reading |
| LSO | 0.278 (0.014) | 0.187 (0.021) | |
| LPR (log price) | -0.529 (0.019) | -0.272 (0.028) | "Its coefficient is consistently strongly negative" (PDF p.29 [25]) |
| LVO | -0.082 (0.015) | -0.000 (0.021) | |
| SCALE / SHAPE | 1.927 / -0.404 | 1.804 / -0.526 | shape "more than 117 standard errors from one" (PDF p.29 [25]) |

- The Cox estimates (Table 9, PDF p.50) carry the same MQLP sign (buy 5.312, sell -5.349) and the same TURN sign in buy first fill (-0.024 against AFT -0.252). STKV flips: Cox buy +0.104 against AFT -0.414. That is the STKV inconsistency the paper itself notes (PDF p.31 [27]; see D4).
- Limit size: "execution times are quite sensitive to some explanatory variables, e.g., limit price, but not to others, e.g., limit shares" (PDF p.37 [33]). Also: "the size of a limit order has relatively little impact on its time-to-completion" (PDF p.36 [32]). The paper flags a selection issue in that result: "traders may avoid submitting very large limit orders" (PDF p.36 [32]).

### A2. Their finding on hypothetical executions (PDF p.12-p.18 [8-14]; Tables 4-5 at PDF p.44-45)

- **Theoretical (first-passage) model.** Geometric Brownian motion, fill when the price first reaches the limit (PDF p.13 [9], eq. 3.2). Direction: fills too early.
  - "implies that the FPT model vastly underestimates limit-order execution times" (PDF p.15 [11]).
  - "Even the smallest entry in this column-26.4% for GE-is still over twice the theoretical value of 10%" (PDF p.15 [11]). Table 4, ABT decile 10 = 41.0%, PG decile 10 = 74.6% (PDF p.44 [Table 4]).
  - "what the FPT model predicts as the 90-th percentile of execution times is less than the empirical median execution time for DWD, PAC, PG, and SLE limit orders!" (PDF p.15 [11]).
- **Empirical (transaction-data) model.** Fill at the first print at or below the limit (PDF p.16 [12]). The paper calls this a bound: "This time-to-execution will obviously be a lower bound for the actual time-to-execution" and "It will equal the actual execution time only if the actual limit order is at the top of the queue" (PDF p.16 [12]).
  - Upper bound: first print strictly below the limit, or the last time the market equals the limit (PDF p.16-17 [12-13]).
  - Table 5, ABT (PDF p.45 [Table 5]): lower bound 15.58 min, upper bound 60.12 min, actual 25.39 min. "the mean lower-bound execution time understates the mean actual execution time and the upper-bound execution time overstates it" (PDF p.17 [13]).
  - Actual minus lower bound is significant for all 16 stocks: "they range from 5.93 (VO) to 18.18 (GE)" (PDF p.17 [13]).
- **Mechanism named by the authors.** "the most obvious being the assumption that the hypothetical limit order is executed when the limit price is first attained. Such an assumption implicitly presumes that there are no other limit orders with the same limit price and higher time priority" (PDF p.18 [14]).
- **Verdict.** "In summary, hypothetical limit-order executions are very poor substitutes for actual limit-order data." (PDF p.18 [14]). The paper reports time distributions, not fill probabilities, so it does not quantify the bias in fill probability.

### A3. Headline: time to execution against distance (PDF p.36 [32]; Table 11 at PDF p.55 [Table 11])

- "the probability of an ABT limit-buy order surviving 20 minutes drops from about 95% to just over 20% when the limit price changes from one tick below to one tick above the original limit price." (PDF p.36 [32]).
- Copied row, ABT, buy, time-to-completion model (Table 11 is rotated; read by eye). Columns: Price, Shares, Bid, Offer, Market, -2 ticks, -1 tick, 0 tick, +1 tick, +2 ticks, Completion time (minutes):
  - `ABT | 31+3/8 | 18 | 31+1/4 | 31+3/8 | 31+1/4 | 100.557 | 23.144 | 0.128 | 0.066 | 0.013 | 0.167`
- Inference: the step from the bid (-1 tick) to the offer (0 tick) moves the median from 23.1 to 0.13 minutes, a factor of about 180. The MQLP term alone gives about 3 per 1/8 tick (for buys, exp(8.744 x 0.125)). The rest comes from the piecewise depth term MKD1, which switches on at the bid (formula at PDF p.24 [20]). So part of the price response is a regime change at the quote, not a smooth function of distance. I did not recompute the model (no covariate values).

---

## B. Answer 4 (my inference; marked as such)

### B1. What `rows.parquet` contains (script `r513_check.py`, scratch)

- 72,072 rows = 132 coins x 91 decision days (2026-08-17 to 2026-11-15) x 2 sides x 3 horizons (1, 6, 24 h). The 68 thin coins give 37,128 rows.
- Columns (14): `t` (ms, decision at 00:00 UTC), `side`, `h`, `fill_cons`, `fill_opt`, `passive_bp`, `passive_opt_bp`, `taker_bp`, `saving_bp`, `saving_opt_bp`, `key` (coin), `thin`, `volume_usd`, `hs_bp`.
- One row is one hypothetical resting order: a limit at mid x (1 -/+ hs), resting from t. The fill indicator is observed only at horizon h. There is no fill time, so each row is a single binary outcome with censoring at h (the taker fallback).
- `hs_bp` and `volume_usd` have one value per coin (verified). So within a coin the distance from mid, the spread, the volume and the depth are all fixed. Only the time and side vary within a coin. Order size is fixed at $1,000 (FINDINGS.md:68-69).
- Not in the rows: distance variation, depth at the level, volatility, prior-trade side, time of day, limit size.
- `fill_opt` equals `fill_cons` on all 72,072 rows (verified). So the touch rule adds nothing at this resolution (FINDINGS.md:36-38).

Summary at H = 6 h, thin coins (12,376 rows):

| Quantity | Value |
|---|---|
| Fill rate, conservative | 85.2% (both sides); buy 88.0%, sell 82.4% |
| Fill rate by horizon (thin, both sides) | 63.6% (1 h), 85.2% (6 h), 94.1% (24 h) |
| Taker cost, mean | 20.0 bp |
| Passive cost, mean | 15.1 bp (saving 4.91 bp) |
| Passive cost if filled, mean | -9.29 bp |
| Passive cost if not filled, mean | 155.4 bp (133.4 bp above taker) |

These reproduce FINDINGS.md:30-32 (85%, 15.1 vs 20.0, 133 bp). FINDINGS.md:35 says prices fell over most of the window. That fits the buy-over-sell fill gap, an inference: drift, not side liquidity, may drive it.

Fill rate by spread quintile, thin coins, H = 6 h: 91.1%, 88.7%, 86.8%, 80.9%, 78.1% (quintile median hs from 5.5 to 22.8 bp).

### B2. Does the conservative fill address the paper's hypothetical-fill critique? (inference)

- **The rule.** The code checks 5-minute candles that close inside (t0, t0+H]: conservative `lo < limit` for buys (`scripts/run_passive_kraken.py:186`), optimistic `lo <= limit`. PREREG.md:48-51 says "A print through the level means the level was cleared, so the order filled in full at its limit."
- **What it addresses.** The paper's top-of-queue presumption (PDF p.18 [14]) bites on touches. Under price-time priority, a print strictly through the limit requires all bids at that level to have been consumed first. So the strict-through rule is a queue-consistent first-fill criterion, absent cancellations and hidden orders. The optimistic touch rule does not have this property. The conservative rule answers the top-of-queue part of the critique.
- **What it does not address.**
  1. **No validation.** The paper's method compares hypothetical with real fills. R513 has no real fills ("Paper only ... nothing can place an order", PREREG.md:13). Its fill rates are untested against actual executions, which the paper shows can differ a lot in timing (Table 5).
  2. **Bar resolution.** The check sees the lowest print in a 5-minute bar, not the order of prints within it. Latency between decision and order arrival is unmodelled (PREREG.md:86-90).
  3. **Cancellations and queue loss.** The paper's real orders are cancelled, corrected and resubmitted (PDF p.8-9 [4-5], Figure 1 text), and non-filled orders wait longer than filled ones (PDF p.10 [6]). R513 has no queue loss from others' cancellations before H. Its own selection bias (validity selects filled orders) is the largest optimistic bias the gatefill lane names: "Validity selects filled orders (the largest optimistic bias)." (`experiments/gatefill_fwd/FINDINGS.md:67`). That is the same censoring problem the paper emphasises (PDF p.6 [2]).
  4. **No sign on fill probability.** The paper's upper bound overstates times and its lower bound understates them. Strict-through first passage is not either bound (the upper bound also waits for the last touch). So the paper gives no direction for R513's conservative fill probability.

### B3. What the lab could fit, and what would change the maker cost model

- **(i) Logit on the existing rows.** P(fill within H) = logistic(a + b hs_bp + c log volume_usd + d buy + e h). My quick IRLS fit at H = 6 h, thin coins (n = 12,376), coin-clustered sandwich SE:

  | Term | Coefficient | Cluster SE | z |
  |---|---|---|---|
  | const | -0.907 | 0.458 | -1.98 |
  | hs_bp (per bp) | -0.0424 | 0.0098 | -4.34 |
  | log volume_usd | +0.320 | 0.042 | 7.62 |
  | buy | +0.464 | 0.060 | 7.76 |

  Limits: only 68 coins identify the spread and volume terms, the SEs do not cluster by day, and market-wide drift makes days correlated. Treat this as a description, not evidence.

- **(ii) The paper's distance ladder.** The same 5-minute candles can place limits at hs x {0, 0.5, 1, 1.5, 2} and give fill-by-H as a function of distance. That is the analogue of Table 11 and Figure 7. A censored estimator (the paper's Kaplan-Meier, PDF p.14 [10] and footnote 7) with the taker fallback as the censoring rule gives time-to-fill.

- **(iii) Break-even.** Passive cost equals taker cost when f = (P_u - taker)/(P_u - P_f) = (155.44 - 20.01)/(155.44 + 9.29) = **0.822**. Observed is 0.852. Each 1 pp lower fill rate adds about 1.65 bp to the mean passive cost. The saving therefore survives only about a 3 pp fill shortfall (inference, from the means above).

- **What would change the maker cost model:**
  - a realistic placement (inside the spread, or with queue-loss proxies) that gives fill-by-6h below about 82% on thin coins: the saving is gone;
  - a placebo with decision times shifted at random and the same rule: if its fill rate matches the decided one, the fill is drift, not liquidity (the buy-sell gap of 88.0% vs 82.4% points this way);
  - a steep fill-versus-offset curve (the paper's "doubling or tripling with one tick", PDF p.36 [32]): then the half-spread offset is not the cost minimum;
  - the first decisive observation is a forward lane with real Kraken fills, compared with the rule's predicted fills, as the paper's Table 5 does for NYSE.

---

## C. Answer 5 (non-fills, censoring, adverse move)

- **Non-fills are censoring, and the paper says they carry information.** "the fact that a limit order is cancelled after, say, 30 minutes does yield one piece of useful information: the limit order 'survived' for at least 30 minutes." (PDF p.6 [2]).
- **Ignoring them biases the estimate.** "ignoring censored observations can bias the estimator of the conditional distribution of execution times dramatically." (PDF p.6 [2]). The decile counts use Kaplan-Meier for the same reason (PDF p.14 [10]; footnote 7).
- **Non-fills wait longer.** "the time-to-expiration or time-to-cancellation of the non-executed orders is longer than the fill times." (PDF p.10 [6]).
- **Adverse price move after a non-fill: silent.** The paper has no term for the price path during or after an unfilled order. Its only price-path remarks concern the GBM assumption: "The assumption of a geometric Brownian motion tends to imply smaller price changes over short intervals than are observed in the data." (PDF p.35 [31]). It also says "short-term mean reversion ... can lead to longer execution times" (PDF p.15 [11]). Neither measures a drift cost.
- **The opportunity cost is named, not measured.** "For some trades, the uncertainty in execution time is unimportant, but for others, the opportunity cost of waiting can be significant." (PDF p.5 [1]).
- **Implication.** The paper neither supports nor contradicts R513's finding that unfilled orders cost about 133 bp more than taking at once. R513 measures that drift directly on mark prices (FINDINGS.md:32). Given the paper's censoring logic, R513's cost should be read conditional on the fill outcome, which is selected (section B2.3).

---

## D. What I could not verify

1. **Scan quality.** No text layer and no OCR (no tesseract). Quotes are from my visual reading at 150 dpi. Table 11 is rotated and read by eye. Digits in Tables 8, 9 and 11 should be re-read against the scan or the JFE copy.
2. **Published version.** The JFE 65 (2002) article was not read; no legal copy was found. The NBER working paper may differ in numbers and text.
3. **Figures 2-8** (PDF p.57-66) were not transcribed. Only their text was read.
4. **Internal inconsistencies in the paper** (to be checked against the JFE copy):
   - **BSID, buy.** The text says "The positive sign on the variable of BSID for buy orders indicates that if the prior transaction has been seller initiated a shorter time-to-execution is expected." (PDF p.28 [24]). Table 8 gives -5.613 (PDF p.49) and Table 9 gives -2.980 (PDF p.50). With BSID = -1 for a seller-initiated prior trade (PDF p.23 [19]), Table 8 implies a longer time. Either I misread or the text is wrong. Unresolved.
   - **STKV, first fill (Cox).** The text says "The estimates are .107 and .117 for the buy and sell models respectively" (PDF p.31 [27]). Table 9 gives 0.104 (buy) and -0.009 (sell).
   - **Table 11 price.** The text gives the -2 tick price as "30 + 1/8" (PDF p.36 [32]). From 31+3/8 with 1/8 ticks, -2 ticks is 31+1/8.
   - **"With only one exception"** (PDF p.28 [24]): the sign exception is not named.
5. **Units.** The paper does not state the units of MQLP. My per-tick multipliers assume dollars and a 1/8 tick: buy exp(8.989 x 0.125) = 3.1 and sell exp(13.674 x 0.125) = 5.5 per tick away from the mid. Both are inference.
6. **Mapping.** The paper is NYSE limit orders, 1994-95, with real fills. R513 is Kraken perps with hypothetical fills. The mapping is structural only, not evidential.
7. **Logit.** My fit is a quick IRLS with coin-clustered sandwich SE, run in the scratch folder. It is not a lab result. Nothing was written under the repo except this file.
8. **Lab files.** I read only the lines cited. I did not check the PREREG's listed reported items (the $1k size, touch-only placement, 15-minute horizon, fill times), which are marked as not computed.
