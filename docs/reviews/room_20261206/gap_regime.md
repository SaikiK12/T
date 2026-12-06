# Why the Bitstamp-Hyperliquid gap trade stopped paying in October-November 2026 (axis G, 2026-12-06)

**Status: post hoc and EXPLORATORY.** Nothing here is pre-registered. No registry, PREREG, `data/` or existing file was touched, and nothing was staged or committed. Scratch work lived in `/projects/sandbox/.scratch/axisG/` and was deleted at the end, so each number has its recipe in section 9. Branch `claude/futures-reading-20261203`. The trial ledger (section 1) was written to scratch at about 17:35 UTC on 2026-12-06, before any statistic below was computed, and the later additions are marked POST-LEDGER.

## 0. Answers first

| Question | Answer |
|---|---|
| Q1. Level effect or sign-persistence effect? | **Mainly a level effect.** Funding gross fell from 12.11 to 4.85 %/yr between P0 (2025-12-05..2026-09-30) and P1 (2026-10-01..2026-11-30). Mean abs G on position coin-days fell from 18.1% to 9.8%, which is 67% of the fall in log terms. Sign persistence fell from 88.5% to 79.2% and carries 30%, but 13 of those 30 points follow from the smaller signals. No sign flips: the 14-day rule never went straight from +1 to -1 in 361 days, and 79% of position days still had the right sign. The rule still earned about 7% a year on each position coin-day, while costs ran at 4.4%/yr of notional, because position changes per position day doubled (0.055 to 0.107) as most signals sat in the 5-10% band near the 5% entry threshold. |
| Q2. Crash week 2026-12-01..06 | BTC fell 26.9% close to close from 12-02 to 12-05 (30.7% to the low); DVOL printed a daily high of 139.31 on 12-04. The trade did not break: net 2x was **+3.8%/yr over the 6 axis days** (+10.1% without the window-end exit charge), but the standard error of a 6-day mean is about 19 points a year, so it says nothing. Mean abs G was 11.1% (P1 9.1%, P0 16.0%). On 12-05 only 3 of 8 positions had the right sign. Outside R551's window; R551's status is not affected. |
| Q3. Regime proxies | **No proxy explains the gap.** Weekly, lagged one week, R2 is 0.0-4.9% for mean abs G and 0.3-3.1% for net. The theory's sign holds for 3 of 4 proxies on mean abs G (HL funding above floor, 30-day return, 30-day vol) and fails for HL open interest, but nothing is distinguishable from zero (best headline p 0.17, Holm p 1.00). Effective sample size is about 10 weeks for mean abs G, so only R2 above about 0.5 could be seen. The proxies did not move when the rent did. |
| Q4. Other pairs | **All three Bitstamp pairs collapsed too**: net 2x P0 to P1 was +7.4 to +1.0 (Kraken), +9.8 to +0.8 (Aster), +8.7 to +0.9 (Extended), against +8.8 to -0.2 for Bitstamp-Hyperliquid on the same 10 coins. Their monthly nets correlate 0.88-0.97, so they are one bet on Bitstamp's own funding. Hyperliquid+Kraken on the same liquid coins earned about 0 throughout (0.0 to -1.6), so it had nothing to lose here. |
| Q5. Decision | P(R551 PASS by look 3) goes from **0.20 to about 0.11** (0.05-0.20 over my assumptions); P(PASS at look 2) from 0.11 to about 0.07; P(FUTILITY_NULL at look 1) is about 0.5. A regime gate on a leverage-demand proxy is not coherent, because no proxy separated the regimes. A gate on the measured gap level is coherent but worth about +1.4%/yr on a stake, below the 1.9%/yr standard error of a 365-day read. Do not stake money, do not freeze a second lane. |

**Three headline numbers**
1. Funding gross 12.11% to 4.85% a year (P0 to P1), net 2x 10.35% to 0.83%; 67% of the funding fall is the level of the gap.
2. All three other Bitstamp pairs fell to +0.8% to +1.0% (from +7.4% to +9.8%); the common cause is on the Bitstamp side.
3. P(R551 passes by look 3): 0.20 to 0.11.

**One-line conclusion.** The Oct-Nov collapse is the gap going back to its December-January size (mean abs G 8-9%), not a sign problem; the rent is Bitstamp's own funding drifting far from Hyperliquid's for months at a time (Feb-May and Aug-Sep), none of the leverage proxies tracks that, and the crash week does not change the picture.

## 1. Trial ledger

Written before any statistic was computed, then extended. Counts: Q1 3, Q2 2, Q3 24, Q4 5, **34 counted trials**. Bonferroni at 34 is alpha 0.0015. Holm is shown per family and over all 34 (descriptive trials enter at p = 1). Every p-value is one-sided in the direction the hypothesis names.

```
# Axis G trial ledger (declared 2026-12-06 ~17:35 UTC, BEFORE any statistic below was computed)

What I had seen before writing this: the user's monthly net figures for R550, rent_theory.md section 3.4/3.6/4,
R550 FINDINGS head, api_atlas.md section 3 (pair screen on 10 coins: whole-year nets only, no monthly split), and the
first and last rows of the pinned CSVs. No monthly |G|, sign-persistence, activity, regression or pair-by-month number.

Periods (axis days, UTC): P0 = 2025-12-05..2026-09-30 (300 d), P1 = 2026-10-01..2026-11-30 (61 d), P2 = 2026-12-01..2026-12-06 (6 d).
Net = R550's primary rule at 2x cost (portfolio_daily.csv net_2x), annualised on one-leg notional. Every statistic is EXPLORATORY.

## Q1 (level vs sign persistence), 3 tests, Holm m=3 (one-sided: P1 worse than P0), moving-block bootstrap of daily series (block 14 d, 5000 reps, seed 7)
1.1 mean |G| (pooled observed coin-days) P1 < P0
1.2 sign persistence = share of position coin-days with sign(G)=S, P1 < P0
1.3 share of coin-days with a position, P1 < P0
Descriptive (no p-value, not counted): exact decomposition of funding gross into exposure x mean|G| x (2p-1) x residual; price leg; cost drag; turnover.

## Q2 (crash week 2026-12-01..06), 2 comparisons, descriptive only (n=6 days, no p-values; counted as 2 trials)
2.1 mean |G| of P2 vs P1 ; 2.2 net_2x of P2 vs P1. Crash verification: Bitstamp and HL BTC daily candles, Deribit DVOL (descriptive).

## Q3 (regime proxies), weekly (52 Mon-Sun weeks 2025-12-08..2026-12-06), outcomes Y1 = weekly mean |G| (ann), Y2 = weekly net_2x (ann)
Primary: predictors known at the START of the week (lag 1): a = HL mean funding above floor (H_d - 24*1.25e-5, pooled coins),
b1 = trailing 30d BTC realized vol, b2 = trailing 30d BTC return, c = HL OI (only if a historical series is retrievable).
 8 univariate OLS tests (4 predictors x 2 outcomes), one-sided positive sign (theory: more leverage demand/vol -> bigger gap), HAC lag 4 t and
 moving block bootstrap (block 4 wk, 5000 reps, seed 7). Holm m=8.
 1 multivariate Y1 ~ a + b1 + b2 (R2, joint test), counted.
Sensitivity (counted): 8 contemporaneous-week versions; 3 monthly versions (Y1 on a, b1, b2); 1 Y1 ~ a + linear time trend.
Total Q3 trials = 8 + 1 + 8 + 3 + 1 = 21. Mechanical-link caveat: a is built from H, which is half of G; flagged in the report.

## Q4 (other pairs), funding only, R549 definitions (trailing 14d sign rule, 5% threshold, 10 slots, 6.5 bp x 2 per unit change, flat for all pairs)
Coins (10, as Axis E): BTC ETH SOL XRP DOGE SUI ADA AVAX LINK HYPE. Pairs: Bitstamp+Kraken, Bitstamp+Aster, Bitstamp+Extended, Hyperliquid+Kraken,
plus the baseline Bitstamp+Hyperliquid on the same 10 coins. Axis window 2025-12-05..2026-12-06.
Test per pair (5 trials, Holm m=5): net_2x in P1 lower than in P0 (block bootstrap as in Q1). Monthly nets are descriptive.

## Q5: no test.

Ledger: Q1 3 + Q2 2 + Q3 21 + Q4 5 = 31 counted trials. Bonferroni at the whole ledger: alpha 0.05/31 = 0.0016. Holm is reported per family AND over all 31.
Anything computed that is not listed above is labelled POST-LEDGER in the report and counted when it is added.

## POST-LEDGER additions (written 2026-12-06 ~18:00 UTC, after Q1 numbers were seen; all labelled POST-LEDGER in the report)
D1 (descriptive, no p-value, not counted): persistence counterfactual = P0 hit-rate-by-|trailing mean| bucket applied to P1's bucket mix.
D2 (descriptive, no p-value, not counted): Dec-Jan vs Oct-Nov vs Feb-Sep month groups; cross-coin SD of B and H by month.
D3 (descriptive): R550 window-end liquidation charge on 2026-11-30 (0.8 turnover x 13 bp) is in the user's +0.2%; the extended run does not charge it.
Q3 add-on, POST-LEDGER, counted (+2 trials -> ledger 33): proxy d = Bitstamp perp daily notional volume (sum over the coins, log, lag 1 week)
  because Q1 showed the rent lives in Bitstamp's own funding dispersion (B), so the leverage-demand side may be Bitstamp's, not Hyperliquid's.
POST-LEDGER (2026-12-06 ~18:20, before any Q3 number): (i) Q3 Y1 and regressor a use the 12 coins WITHOUT ENA (Bitstamp ENA has 4 bars and all-zero funding; rent_theory.md s4 also drops it); Y2 is the R550 portfolio net as is.
(ii) Q3 proxy c = log of DefiLlama's daily "Hyperliquid Perps" open interest (USD; third party, price-contaminated), retrievable, so c is run (counted in the 8 primary tests).
(iii) Q1 sensitivity ex-ENA (descriptive). (iv) Y2 weekly uses net_2x with the last-day exit charge of 2026-12-06 added back (it is a window-end artefact; R550's own 2026-11-30 exit is already absent in the extended run).
(v) probes: two stats-data.hyperliquid.xyz probes were GET not HEAD and pulled about 53 MB into /tmp (deleted, unused); counted against transfer.
POST-LEDGER D5 (descriptive, no p): monthly distribution of Bitstamp 8h funding prints (share exactly 0, quantiles, |print| mean) to look for a rule/formula change in Oct 2026; same for Hyperliquid share at floor.
POST-LEDGER D6 (descriptive): Q1 bridge splits persistence into a signal-size-mix part and a within-bucket part (from D1).
POST-LEDGER (2026-12-06 ~18:50, after Q3 and the Bitstamp-print table were seen; data-dredged, flagged): Q3 trial 24 = Y1 ~ |ret30_lag| (symmetric leverage/imbalance proxy), one-sided positive, same HAC+bootstrap. Ledger total 34. No other symmetric variants will be run.
```

**Holm over all 34.** Seven trials survive at 0.05: Q1.1, Q1.2, Q1.3 and the four Bitstamp pairs of Q4. Hyperliquid+Kraken (Holm 0.070) does not, and no Q3 trial does.

| Trial (34 in the ledger; descriptive trials enter with p = 1) | Raw p | Holm p over all 34 |
|---|---:|---:|
| Q1 1.1 mean abs G, annualised | 0.0002 | 0.0068 |
| Q1 1.2 sign persistence | 0.0002 | 0.0068 |
| Q4 Bitstamp+Hyperliquid (baseline, funding only, 10 coins) | 0.0002 | 0.0068 |
| Q4 Bitstamp+Kraken | 0.0002 | 0.0068 |
| Q4 Bitstamp+Aster | 0.0002 | 0.0068 |
| Q4 Bitstamp+Extended | 0.0002 | 0.0068 |
| Q1 1.3 share coin-days active | 0.0004 | 0.0112 |
| Q4 Hyperliquid+Kraken | 0.0026 | 0.0702 |
| Q3 Y2~b1_con | 0.0408 | 1.0000 |
| Q3 Y1~a_con | 0.0508 | 1.0000 |
| Q3 Y1~b2_con | 0.0692 | 1.0000 |
| Q3 Y1~a+b1+b2 (lag) | 0.1504 | 1.0000 |
| Q3 Y1~b2_lag | 0.1660 | 1.0000 |
| Q3 Y1~b1_con | 0.2169 | 1.0000 |
| Q3 Y1~a_lag | 0.2559 | 1.0000 |
| Q3 Y1~a_lag+trend | 0.2585 | 1.0000 |
| Q3 monthly Y1~b2_lag | 0.2651 | 1.0000 |
| Q3 Y1~abs b2_lag (post-ledger) | 0.2791 | 1.0000 |
| Q3 Y2~b1_lag | 0.2977 | 1.0000 |
| Q3 Y2~b2_lag | 0.3849 | 1.0000 |
| Q3 Y1~b1_lag | 0.4037 | 1.0000 |
| Q3 Y1~c_con | 0.4161 | 1.0000 |
| Q3 monthly Y1~b1_lag | 0.5018 | 1.0000 |
| Q3 Y2~b2_con | 0.5284 | 1.0000 |
| Q3 Y1~c_lag | 0.5737 | 1.0000 |
| Q3 monthly Y1~a_lag | 0.6277 | 1.0000 |
| Q3 Y2~a_lag | 0.6675 | 1.0000 |
| Q3 Y2~a_con | 0.6886 | 1.0000 |
| Q3 Y1~d_lag | 0.7128 | 1.0000 |
| Q3 Y2~c_lag | 0.8836 | 1.0000 |
| Q3 Y2~d_lag | 0.8839 | 1.0000 |
| Q3 Y2~c_con | 0.9044 | 1.0000 |
| Q2 2.1 abs G crash vs P1 | 1.0000 | 1.0000 |
| Q2 2.2 net crash vs P1 | 1.0000 | 1.0000 |

**What the p-values mean.** P1 was chosen because the net collapsed, so a test that mean abs G is lower in P1 selects on the outcome. The tests say the two periods differ, and they cannot say why or forecast. The bootstrap has about four 14-day blocks in P1; its p floor of 0.0002 (1 in 5001) is not informative, and the 90% intervals are the number to read.

## 2. Data and checks

- **Engine.** `scripts/run_bitstamp_px.py` was imported read-only. `verify_before()` confirmed that all 72 pinned inputs match the frozen PREREG hash `3da52e8f932e`. Rebuilding the R550 run from the pinned bytes reproduces `portfolio_daily.csv` and `coin_days.csv` to 1e-16 on every column.
- **Extension to 2026-12-06.** Hyperliquid hourly funding (from 2026-11-25) and daily bars of both venues (from 2026-11-20) were fetched into scratch and appended to the pinned bytes in memory. The fresh fetch agrees with the pinned files on every overlapping row: 1,287 Bitstamp funding prints, 1,872 Hyperliquid prints and 436 bars, no mismatch. Bitstamp funding through 2026-12-06 08:00 UTC was already in the pinned CSVs. The extended run reproduces R550's daily nets through 2026-11-29 exactly.
- **Two window-end effects.** R550 charges a full exit (0.8 units of turnover, 10.4 bp at 2x) on its last day, 2026-11-30. The user's +0.2%/yr for Oct-Nov and +0.8% for Nov include it. The extended run does not charge it, so P1 reads **+0.83%** here (R550's window: +0.21%) and November +2.0% (R550: +0.8%). The extended run charges the same exit on 2026-12-06. Everything else is identical.
- **ENA.** Bitstamp ENA has 4 bars in R550's window and all-zero funding. R550 treats it as missing price, so its coin-days earn nothing. I kept that rule for 12-01..12-06 (I removed the stray Bitstamp ENA bars from 11-30 on). With those bars included the crash week reads **-14.2%/yr** (price leg -12.9%), because the ENA bars show moves of -7.2% and +7.7% on 12-01 and 12-02 that Hyperliquid did not have. R551's PREREG already says ENA will probably fail its 3% coverage rule.
- **Transfer.** About 220 requests, one a second, user agent `axisG-research/1 (public keyless research; no credentials)`. No 4xx or 429. Kept: 5.8 MB. Two exploratory GETs of Hyperliquid's `stats-data` site pulled about 53 MB into `/tmp` by mistake (I meant a HEAD); they were deleted unused. DefiLlama pages added about 1.3 MB. Total about 60 MB, under the 100 MB limit.

## 3. Q1. Level or sign persistence

### 3.1 Monthly decomposition (R550's rule, 2x cost, annualised % of one-leg notional)

| Month | Days | Net 2x | Funding gross | Price gross | Cost drag 2x | Mean abs G | Coin-days with position % | Sign persistence % | Mean coins held | Mean H | Mean B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025-12 (from 12-05) | 27 | -1.8 | 4.6 | -2.9 | 3.5 | 8.5 | 67 | 90 | 6.6 | 3.8 | -1.1 |
| 2026-01 | 31 | 1.9 | 3.6 | 0.1 | 1.8 | 8.3 | 58 | 87 | 5.8 | 4.9 | -0.2 |
| 2026-02 | 28 | 22.9 | 9.6 | 15.9 | 2.5 | 15.4 | 51 | 87 | 5.1 | -1.0 | -13.0 |
| 2026-03 | 31 | 10.3 | 12.1 | -0.1 | 1.7 | 14.3 | 70 | 95 | 7.6 | -0.0 | -10.7 |
| 2026-04 | 30 | 13.0 | 15.0 | 0.6 | 2.6 | 16.3 | 78 | 91 | 10.0 | 2.9 | -10.6 |
| 2026-05 | 31 | 9.8 | 15.2 | -3.1 | 2.4 | 15.9 | 90 | 93 | 11.6 | 6.3 | -8.4 |
| 2026-06 | 30 | 6.9 | 10.3 | 0.6 | 4.1 | 14.8 | 74 | 84 | 9.6 | 3.2 | 2.4 |
| 2026-07 | 31 | 14.3 | 17.0 | 0.2 | 2.9 | 18.0 | 89 | 92 | 11.5 | 8.0 | 7.9 |
| 2026-08 | 31 | 18.9 | 20.0 | 1.9 | 3.0 | 25.3 | 90 | 87 | 11.7 | 10.7 | 25.7 |
| 2026-09 | 30 | 6.9 | 12.6 | -1.7 | 3.9 | 17.9 | 67 | 76 | 8.7 | 11.2 | 19.9 |
| 2026-10 | 31 | -0.3 | 4.2 | 1.0 | 5.5 | 8.8 | 67 | 77 | 8.7 | 7.5 | 4.4 |
| 2026-11 | 30 | 2.0 | 5.6 | -0.2 | 3.3 | 9.5 | 56 | 82 | 7.2 | 3.3 | 3.3 |

Notes. H and B are the mean daily Hyperliquid and Bitstamp funding, annualised. "Sign persistence" is the share of position coin-days where sign(G) equals the position. 2026-12 is in section 4. November reads +2.0% here and +0.8% in R550 (exit charge, section 2).

**Reading.** Four months sit near zero: Dec (-1.8), Jan (+1.9), Oct (-0.3), Nov (+2.0), with mean abs G of 8.3-9.5% and funding gross of 3.6-5.6%. Eight months in between (Feb-Sep) earned 6.9-22.9% with mean abs G of 14-25% and funding gross of 9.6-20.0%. So the pattern is **low, high, low**, with one switch each way in 361 days. The user's +10.35%/yr for Dec-Sep averages the two December-January months at about zero with the eight good ones. February's 22.9% includes a +15.9%/yr price leg; its funding leg was 9.6.

### 3.2 Two periods

| Quantity (annualised %, one-leg notional, unless stated) | P0 12-05..09-30 | P1 10-01..11-30 | P2 12-01..12-06 | P0+P1 (R550 window) |
|---|---:|---:|---:|---:|
| Days | 300 | 61 | 6 | 361 |
| Net 2x | 10.35 | 0.83 | 3.81 | 8.75 |
| Net 1x | 11.77 | 3.05 | 7.76 | 10.30 |
| Net 3x | 8.94 | -1.39 | -0.15 | 7.19 |
| Funding gross | 12.11 | 4.85 | 3.63 | 10.88 |
| Price gross | 1.08 | 0.41 | 8.09 | 0.97 |
| Cost drag 2x | 2.83 | 4.43 | 7.91 | 3.10 |
| Turnover per day (units of one-leg notional) | 0.060 | 0.093 | 0.167 | 0.065 |
| Mean abs G (observed coin-days) | 16.01 | 9.12 | 11.08 | 14.74 |
| Mean abs G (position coin-days) | 18.07 | 9.81 | 15.68 | 16.78 |
| Coin-days with a position, % | 74.8 | 61.3 | 59.0 | 72.4 |
| Sign persistence, % | 88.5 | 79.2 | 71.7 | 87.1 |
| Mean abs trailing 14-d mean G | 14.14 | 7.32 | 7.88 | 12.85 |
| Position changes per position coin-day | 0.055 | 0.107 | 0.043 | 0.063 |
| Mean H | 5.34 | 5.45 | 2.96 | 5.36 |
| Mean B | 2.02 | 3.85 | -2.33 | 2.36 |
| Mean signed G | 3.34 | 1.60 | 5.29 | 3.01 |
| Gross weight held E | 0.821 | 0.784 | 0.767 | 0.815 |
| Capture per position coin-day, S*G, ann. | 15.91 | 7.30 | 8.71 | 14.57 |
| Coin-days with a missing price leg, % | 13.8 | 7.3 | 7.7 | 12.6 |

### 3.3 Tests (family of 3, Holm)

| Test (P1 lower than P0) | P0 % | P1 % | Difference, points | P1/P0 | Block-bootstrap 90% interval of the difference, points | p, one-sided | Holm p (m = 3) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1.1 mean abs G, annualised | 16.01 | 9.12 | -6.90 | 0.57 | -9.5 to -5.3 | 0.0002 | 0.0006 |
| 1.2 sign persistence | 88.5 | 79.2 | -9.3 | 0.89 | -12.6 to -5.8 | 0.0002 | 0.0006 |
| 1.3 share coin-days active | 74.8 | 61.3 | -13.6 | 0.82 | -23.9 to -8.4 | 0.0004 | 0.0006 |

Block bootstrap: 14-day moving blocks of daily sums, 5,000 resamples, seed 7, each period resampled on its own. All three fall and the intervals exclude zero by a wide margin. Mean abs G fell to 0.57 of its P0 value, sign persistence to 0.89 and the share of coin-days with a position to 0.82.

### 3.4 Where the fall in funding comes from (exact multiplicative split)

Funding gross F = 365 x E x m, with E the gross weight held and m the weighted capture per position coin-day. Capture is split into the level of abs G on position coin-days, 2p-1 (p is the hit rate of the sign), an interaction K, and the share of position coin-days that earn.

| Factor of funding gross F = 365 x E x capture | P0 | P1 | Change in ln | Share of the fall |
|---|---:|---:|---:|---:|
| Exposure (gross weight held) | 0.821 | 0.784 | -0.047 | 5% |
| Position coin-days that earn (observed gap and price), weighted vs unweighted | 0.927 | 0.849 | -0.088 | 10% |
| Level: mean abs G on position coin-days | 18.07% | 9.81% | -0.611 | 67% |
| Sign persistence, 2p-1 | 0.770 | 0.584 | -0.276 | 30% |
|   of which: smaller signals (P0 hit rate by signal size, applied to P1's mix) |  |  | -0.115 | 13% |
|   of which: lower hit rate at the same signal size |  |  | -0.161 | 18% |
| Interaction: size of abs G correlated with a right call (K) | 1.143 | 1.273 | +0.108 | -12% |
| Total: funding gross | 12.11% | 4.85% | -0.914 | 100% |

| Net bridge, %/yr of one-leg notional | P0 | P1 | Change (cost sign flipped: a higher drag is negative) |
|---|---:|---:|---:|
| Funding gross | 12.11 | 4.85 | -7.25 |
| Price gross | 1.08 | 0.41 | -0.67 |
| Cost drag at 2x | 2.83 | 4.43 | -1.60 |
| Net at 2x | 10.35 | 0.83 | -9.52 |

Of the 9.52 points the net fell, funding explains 7.25, price 0.67 and cost 1.60. The cost rise is churn, not a change in fees: turnover per day rose 56% (0.060 to 0.093).

### 3.5 Is the persistence fall a separate effect? (POST-LEDGER D1, descriptive)

Hit rate depends on how large the trailing signal is. P0's hit rate by size of the trailing mean (5-10%, 10-20%, 20-40%, 40%+) was 81%, 91%, 93%, 98%. Applying those to P1's mix of signal sizes predicts 84.3% against 88.5% in P0 and an actual 79.2%. So about 45% of the 9.3-point drop follows from smaller signals and 55% (5.1 points) is a lower hit rate at the same size, mostly in the 10-20% bucket (91% to 84%, 139 position coin-days). The noise around the trailing mean fell less than the signal (SD 17.4% to 11.7%, against mean abs signal 17.4% to 10.5%), so the signal-to-noise ratio went from 1.0 to 0.9.

| Persistence counterfactual (POST-LEDGER D1) | Value |
|---|---:|
| Hit rate of the trailing sign, P0 hit rate by signal size applied to P1's mix (predicted P1) | 84.3% |
| Actual P1 hit rate | 79.2% |
| Actual P0 hit rate | 88.5% |
| Mean abs trailing 14-d mean G on position coin-days, P0 / P1 | 17.4% / 10.5% |
| SD of (G minus its trailing mean) on position coin-days, P0 / P1 | 17.4% / 11.7% |

The signal-size mix is what drives churn: **66% of P1 position coin-days had a trailing mean of 5-10%** (P0: 32%), right above the 5% entry threshold.

### 3.6 Where the level went (POST-LEDGER D2, descriptive)

| Month | Mean H | Mean B | Cross-coin SD of H (daily, averaged) | Cross-coin SD of B | Mean abs G | Days with G > 0, % | Days with H within 2e-5/day of the floor, % |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-12 | 3.8 | -1.1 | 7.0 | 4.3 | 8.5 | 74 | 24 |
| 2026-01 | 4.9 | -0.2 | 5.7 | 4.2 | 8.3 | 77 | 34 |
| 2026-02 | -1.0 | -13.0 | 9.9 | 14.5 | 15.4 | 76 | 11 |
| 2026-03 | -0.0 | -10.7 | 8.8 | 12.6 | 14.3 | 80 | 18 |
| 2026-04 | 2.9 | -10.6 | 7.6 | 14.7 | 16.3 | 89 | 17 |
| 2026-05 | 6.3 | -8.4 | 6.0 | 12.3 | 15.9 | 91 | 34 |
| 2026-06 | 3.1 | 2.4 | 9.9 | 18.6 | 14.8 | 60 | 27 |
| 2026-07 | 8.0 | 7.9 | 4.0 | 23.8 | 18.0 | 65 | 53 |
| 2026-08 | 10.7 | 25.7 | 6.4 | 32.9 | 25.3 | 45 | 33 |
| 2026-09 | 11.2 | 19.9 | 5.7 | 26.6 | 17.9 | 45 | 46 |
| 2026-10 | 7.5 | 4.4 | 5.3 | 11.2 | 8.8 | 70 | 36 |
| 2026-11 | 3.3 | 3.3 | 6.8 | 12.0 | 9.5 | 56 | 21 |
| 2026-12 | 3.0 | -2.3 | 7.8 | 14.2 | 11.1 | 65 | 15 |

Hyperliquid's mean funding did not change (5.3% in P0, 5.5% in P1); the change is on the Bitstamp side. In Feb-May Bitstamp's mean funding was -8% to -13% and the cross-coin SD of B was 12-15%; in Jul-Sep it was +8% to +26% with a SD of 24-33%; in Oct-Nov it was +3% to +4% with a SD of 11-12%. Bitstamp's funding prints show it:

| Month | Prints (12 coins) | Prints exactly 0, % | Mean abs print, 1e-4 | P5 | Median | P95 | Prints > 0, % |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-11 | 540 | 41 | 0.67 | -2.18 | 0.00 | 0.46 | 9 |
| 2025-12 | 798 | 64 | 0.26 | -1.12 | 0.00 | 0.76 | 9 |
| 2026-01 | 759 | 65 | 0.25 | -0.92 | 0.00 | 0.85 | 12 |
| 2026-02 | 756 | 25 | 1.43 | -4.94 | -1.07 | 0.21 | 7 |
| 2026-03 | 920 | 23 | 1.17 | -3.23 | -0.87 | 0.48 | 7 |
| 2026-04 | 1070 | 21 | 1.30 | -3.77 | -0.73 | 0.70 | 8 |
| 2026-05 | 1116 | 26 | 1.09 | -3.64 | -0.42 | 0.98 | 11 |
| 2026-06 | 1033 | 24 | 1.45 | -3.22 | 0.00 | 4.08 | 39 |
| 2026-07 | 1116 | 26 | 1.67 | -2.38 | 0.00 | 5.85 | 44 |
| 2026-08 | 1116 | 16 | 3.01 | -1.62 | 1.50 | 10.10 | 70 |
| 2026-09 | 1080 | 18 | 2.07 | -0.21 | 1.10 | 7.19 | 77 |
| 2026-10 | 1116 | 30 | 0.89 | -1.55 | 0.07 | 2.71 | 51 |
| 2026-11 | 1080 | 32 | 0.85 | -1.66 | 0.00 | 3.00 | 41 |
| 2026-12 | 204 | 31 | 1.04 | -3.56 | 0.00 | 2.10 | 41 |

Dec-Jan: 64-65% of Bitstamp's prints were exactly zero. Feb-May: negative skew, 7-11% of prints positive. Aug-Sep: 70-77% positive. Oct-Nov: 51% and 41% positive, median about 0. The one-sided months are the high-rent months; in Oct-Nov the prints are two-sided again. The Bitstamp funding formula and unit are unverified (`bitstamp_verify.md` 1.4), and the drop in zero prints between January and February (65% to 25%) is unexplained. I compared the print distributions but did not read Bitstamp's documentation, so I cannot say whether a rule changed.

## 4. Q2. The crash week (POST HOC; 2026-12-01..06 are outside R551's window)

**Crash facts, from candles pulled today.** Bitstamp BTC spot: close 58,863 on 12-02, close 43,025 on 12-05, **-26.9%**, intraday low 40,782 on 12-05 (**-30.7%**). Bitstamp perp and Hyperliquid BTC closes agree to within 0.3% every day (52,764 / 52,850 on 12-03). Deribit DVOL (daily): 49.7 to 51.2 on 12-01..02, high **139.31** on 12-04, close 132.15, 102.36 on 12-05, 92.06 on 12-06; the highest daily high in the series since 2025-09. The press numbers hold.

| Axis day | BTC Bitstamp perp day return % | BTC Hyperliquid % | Mean abs G (annualised %) | Mean H | Mean B | Coins held | Sign persistence % | Max abs price mismatch across coins % | Funding earned, bp | Price earned, bp | Turnover | Net 2x, bp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-11-26 | +1.1 | +1.1 | 13.6 | -1.0 | 6.1 | 8 | 100 | 0.56 | +3.8 | +5.1 | 0.1 | +7.6 |
| 2026-11-27 | +0.2 | +0.2 | 10.6 | 7.4 | 7.9 | 8 | 88 | 1.93 | +2.8 | -10.4 | 0.0 | -7.5 |
| 2026-11-28 | -1.0 | -1.1 | 9.1 | 5.8 | 5.8 | 8 | 88 | 1.87 | +2.6 | -32.8 | 0.0 | -30.2 |
| 2026-11-29 | -0.9 | -0.9 | 12.8 | -0.8 | 3.3 | 8 | 100 | 1.16 | +4.0 | +26.4 | 0.0 | +30.4 |
| 2026-11-30 | +1.1 | +1.1 | 12.4 | 1.2 | 6.5 | 8 | 100 | 2.66 | +3.9 | +14.0 | 0.0 | +18.0 |
| 2026-12-01 | -0.7 | -0.7 | 9.1 | 5.3 | 7.8 | 8 | 100 | 0.43 | +2.5 | +3.7 | 0.0 | +6.3 |
| 2026-12-02 | +0.1 | +0.1 | 8.8 | 8.2 | 5.2 | 7 | 71 | 0.27 | +1.0 | +0.8 | 0.1 | +0.6 |
| 2026-12-03 | -1.3 | -1.3 | 7.0 | 3.6 | 1.1 | 7 | 71 | 0.24 | +0.7 | +0.5 | 0.0 | +1.2 |
| 2026-12-04 | -10.4 | -10.3 | 9.6 | 2.0 | -0.8 | 8 | 75 | 1.06 | +1.1 | +7.4 | 0.1 | +7.2 |
| 2026-12-05 | -13.9 | -13.9 | 15.9 | 2.6 | -13.0 | 8 | 38 | 0.53 | -0.6 | -3.0 | 0.0 | -3.6 |
| 2026-12-06 | -5.3 | -5.3 | 16.1 | -3.9 | -14.3 | 8 | 75 | 0.26 | +1.2 | +3.8 | 0.8 | -5.4 |

Nov 26-30 rows are context. The 12-06 net includes the window-end exit charge (turnover 0.8, 10.4 bp); without it 12-06 is +5.0 bp.

| 6 axis days, 12-01..12-06 | Value |
|---|---|
| Net 2x, including the 12-06 exit charge | +3.8%/yr |
| Net 2x, without it | +10.1%/yr |
| Funding gross / price gross / cost drag | +3.6 / +8.1 / 7.9 %/yr |
| Standard error of a 6-day mean, from P0's daily SD (13 bp) | about 19 points a year |
| Rolling 6-day net in R550's window (P5 / P25 / median / P75 / P95) | -5.9 / +0.6 / +6.0 / +14.8 / +28.5 %/yr; 12-01..06 without exit sits at the 63rd percentile |
| Mean abs G, 12-01..06 | 11.1% (P1 9.1%, P0 16.0%) |
| Mean signed G (Hyperliquid minus Bitstamp), 12-01..06 | +5.3%/yr (P1 +1.6%, P0 +3.3%); G above 0 on 65% of coin-days ex ENA (Oct 70%, Nov 56%) |
| Sign persistence | 71.7% (46 position coin-days) |

**What happened.** (2.1) Mean abs G was 11.1% against 9.1% in P1: a little higher, still well under P0's 16.0%. On 12-05 and 12-06 it was 16%, because Bitstamp's mean funding went to -13% and -14% a year while Hyperliquid's stayed near zero; the 14-day signals were still set from before the crash, and on 12-05 only 3 of 8 positions were on the right side. (2.2) The price legs did not hurt: the largest price mismatch across the 12 coins was 1.1% on 12-04, and the net on every crash day (12-03, 12-04) was between +1 and +7 bp. The week looks like any other 6-day window of this trade. Six days cannot show a regime change in either direction; the 12-05 and 12-06 rise in abs G looks like the start of the Feb-Apr pattern (Bitstamp funding strongly negative), and may be nothing.

**R551.** The window starts 2026-12-07. R551's PREREG says 12-01..06 were looked at by the requester and uses them only as signal input for the first scored days. I changed no rule, pin or file. The one thing reading them shows is that R551's first scored days start from positions formed in the crash week. On 12-05, 5 of 8 positions had the wrong sign (2 of 8 on 12-06), and their 14-day means need several days to turn, so the first scored days may start slightly negative. That is an expectation, not a measurement, and R551's rule is unchanged.

## 5. Q3. Regime proxies and the theory's sign

**Design.** 52 Mon-Sun weeks (2025-12-08..2026-12-06). Y1 is weekly mean abs G (12 coins, ENA excluded). Y2 is weekly net 2x (R550 daily net, window-end exit charge added back). Predictors known at the start of the week: a is Hyperliquid mean funding above the 0.01%/8h floor (3e-4 a day; signed, pooled over coins), b1 and b2 are trailing 30-day BTC realised vol and return (Bitstamp spot daily), c is log Hyperliquid open interest. **Hyperliquid's open interest has no history on its own API** (`metaAndAssetCtxs` is current only; `stats-data` open-interest is 403). I used DefiLlama's daily "Hyperliquid Perps" open interest (USD, from 2024-12-24; third party, and it falls with price). Theory: more leveraged demand, bigger gap, so one-sided positive. Inference: OLS with HAC (Newey-West lag 4) and a 4-week moving block bootstrap on (x, y) rows, 5,000 resamples, seed 7. Headline p is the larger of the two.

### 5.1 Regimes against the proxies

| Weeks | Y1 mean abs G % | Y2 net 2x % | a: HL funding above floor % | b1: 30-d BTC vol % | b2: 30-d BTC return % | c: HL open interest, USD bn (week mean) | d: Bitstamp perp notional, USD m a day |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dec-Jan (8 wk) | 8.3 | 1.2 | -5.44 | 35 | -1.2 | 3.79 | 13.0 |
| Feb-Sep (35 wk) | 17.8 | 12.8 | -6.11 | 43 | -0.5 | 4.48 | 25.2 |
| Oct-Dec (9 wk) | 9.1 | 1.2 | -5.46 | 37 | -7.8 | 7.03 | 88.5 |

The proxies a, b1 and b2 are about the same in Feb-Sep and Oct-Dec (a: -6.1% against -5.5%; vol: 43% against 37%; return: -0.5% against -7.8%). Hyperliquid open interest was **57% higher** in Oct-Dec than in Feb-Sep, and Bitstamp's perp notional on the 12 coins was 3.5 times higher, while mean abs G fell by half. At the regime level the open-interest sign is the opposite of the theory's (if open interest is leveraged demand), and if it is capacity, the sign is right. The data cannot say which. The weekly series do not separate them either (Bitstamp BTC perp volume was about 8 m a day in Feb-Sep, 16 m in Oct, 54 m in Nov).

### 5.2 Primary tests (8, Holm m = 8)

| Outcome | Predictor (lagged one week) | Slope | Slope per 1 SD (std beta) | R2 % | HAC t (lag 4) | p HAC, one-sided + | p block bootstrap, one-sided + | Holm p (m = 8) | Effective n | Theory's sign holds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Y1 mean abs G | a: HL funding above floor | +0.286 | +0.20 | 4.2 | +0.77 | 0.220 | 0.256 | 1.00 | 10 | yes |
| Y1 mean abs G | b1: 30-d BTC realised vol | +0.019 | +0.04 | 0.2 | +0.24 | 0.404 | 0.384 | 1.00 | 9 | yes |
| Y1 mean abs G | b2: 30-d BTC return | +0.104 | +0.22 | 4.9 | +1.25 | 0.106 | 0.166 | 1.00 | 11 | yes |
| Y1 mean abs G | c: log HL open interest | -0.003 | -0.01 | 0.0 | -0.07 | 0.527 | 0.574 | 1.00 | 9 | no |
| Y2 net 2x | a: HL funding above floor | -0.232 | -0.09 | 0.8 | -0.42 | 0.663 | 0.667 | 1.00 | 45 | no |
| Y2 net 2x | b1: 30-d BTC realised vol | +0.049 | +0.06 | 0.4 | +0.58 | 0.282 | 0.298 | 1.00 | 44 | yes |
| Y2 net 2x | b2: 30-d BTC return | +0.044 | +0.05 | 0.3 | +0.30 | 0.382 | 0.385 | 1.00 | 43 | yes |
| Y2 net 2x | c: log HL open interest | -0.061 | -0.17 | 3.1 | -1.19 | 0.884 | 0.873 | 1.00 | 47 | no |

R2 is 0.0-4.9% for Y1 and 0.3-3.1% for Y2. Residual autocorrelation of Y1 is 0.68, so 52 weeks carry about 10 independent observations; Y2 is close to white (effective n 43-47).

| Model | R2 % | Adjusted R2 % | Coefficients (HAC t) | Joint test |
|---|---:|---:|---:|---:|
| Y1 ~ a + b1 + b2 (lagged) | 9.6 | 4.0 | slopes a +0.27 (t +0.75), b1 +0.11 (t +1.28), b2 +0.10 (t +1.58) | Wald chi2(3) 5.31, p 0.15 |
| Y1 ~ a (lagged) + week number | 4.5 | n/a | slope a +0.25 (t +0.65), trend +0.025 points a week (t +0.21) | n/a |

### 5.3 Sensitivities (counted)

| Outcome | Predictor | Slope | R2 % | HAC t | Headline p (larger of HAC and bootstrap, one-sided +) |
|---|---:|---:|---:|---:|---:|
| Y1 | a: HL funding above floor (same week) | +0.602 | 18.6 | +1.77 | 0.051 |
| Y1 | b1: 30-d BTC realised vol (same week) | +0.039 | 0.9 | +0.78 | 0.217 |
| Y1 | b2: 30-d BTC return (same week) | +0.177 | 16.2 | +1.71 | 0.069 |
| Y1 | c: log HL open interest (same week) | +0.014 | 0.5 | +0.31 | 0.416 |
| Y2 | a: HL funding above floor (same week) | -0.312 | 1.5 | -0.49 | 0.689 |
| Y2 | b1: 30-d BTC realised vol (same week) | +0.291 | 14.4 | +2.14 | 0.041 |
| Y2 | b2: 30-d BTC return (same week) | -0.011 | 0.0 | -0.07 | 0.528 |
| Y2 | c: log HL open interest (same week) | -0.085 | 5.8 | -1.31 | 0.904 |
| Y1 | d: log Bitstamp perp notional (POST-LEDGER) (lagged) | -0.009 | 1.3 | -0.56 | 0.713 |
| Y2 | d: log Bitstamp perp notional (POST-LEDGER) (lagged) | -0.024 | 2.6 | -1.19 | 0.884 |
| Y1 | abs b2 (POST-LEDGER, lagged) | +0.064 | 0.8 | +0.59 | 0.279 |

Same-week versions look better (Y1 on a: R2 18.6%, p 0.051; Y1 on b2: R2 16.2%, p 0.069; Y2 on vol: R2 14.4%, p 0.041), but a is built from H and H is half of G, so the same-week link is partly mechanical, and none of the three survives Holm at m = 8 (the smallest, 0.041, becomes 0.33). The |b2| version (POST-LEDGER) tests whether both a crash and a rally raise the gap: R2 0.8%.

### 5.4 Monthly (12 points, counted)

| Predictor (previous month / month start) | Slope | R2 % | Pearson | Spearman | Permutation p, one-sided + |
|---|---:|---:|---:|---:|---:|
| a: HL funding above floor | -0.152 | 1.1 | -0.11 | -0.06 | 0.63 |
| b1: 30-d BTC realised vol | -0.004 | 0.0 | -0.01 | +0.06 | 0.50 |
| b2: 30-d BTC return | +0.078 | 4.2 | +0.21 | +0.24 | 0.27 |

The month-level a (previous month) was at its highest value of the year, -0.07%, just before Oct, when mean abs G fell from 18.1% to 8.6% (ex ENA). Monthly correlation with Y1 is -0.11.

### 5.5 What this says about the theory

- **Sign.** The predicted positive sign holds for a, b1 and b2 on Y1 (std betas +0.20, +0.04, +0.22) and fails for open interest (-0.01) and Bitstamp volume (-0.11). It holds in 5 of the 8 primary cells. None is significant.
- **Power.** With effective n of 10, a one-sided 5% test with 80% power needs r of about 0.73 (R2 0.54). For Y2 with effective n of 44, r of 0.37 (R2 0.14). These regressions could not have found a moderate effect. They are not evidence against the theory.
- **What they do show.** The leverage proxies did not move across the regime change, so whatever drove the Oct-Nov fall is not in them. `rent_theory.md` section 3.6 reads the fall as a drop in leveraged demand after liquidations in November. Hyperliquid's mean funding did not fall in Oct-Nov (5.5% against 5.3%), and the gap fell in October, before November's decline. The gap changed on the Bitstamp side.

## 6. Q4. Other pairs (funding only, R549's engine, flat 2x cost, 10 coins, 2025-12-05..2026-12-06)

Coins: BTC ETH SOL XRP DOGE SUI ADA AVAX LINK HYPE. Funding histories: Kraken `historicalfundingrates` (hourly, one year), Aster `fundingRate` (3 prints a day, HYPE 6), Extended `info/{market}/funding` (hourly), Bitstamp and Hyperliquid as above. The engine's own `aggregate`, `evaluate`, `signal_from` and cost functions were used; a day counts only if the venue shows exactly its usual number of prints on distinct hours. The 6.5 bp per leg-side is the engine's, flat for every pair, not each venue's fee.

| Pair (funding only, 2x cost, 10 coins) | 2025-12 | 2026-01 | 2026-02 | 2026-03 | 2026-04 | 2026-05 | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 | Dec 1-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bitstamp+Hyperliquid (baseline, funding only, 10 coins) | 2.2 | 2.6 | 7.6 | 10.5 | 13.5 | 13.1 | 7.1 | 14.8 | 14.2 | 1.3 | -1.7 | 1.2 | -1.4 |
| Bitstamp+Kraken | 0.4 | 1.2 | 5.6 | 8.9 | 9.9 | 7.4 | 6.4 | 13.8 | 15.3 | 3.5 | -1.4 | 3.4 | 1.4 |
| Bitstamp+Aster | 1.6 | 0.7 | 8.5 | 13.2 | 14.8 | 13.8 | 10.3 | 16.2 | 15.1 | 2.8 | 0.9 | 0.8 | -0.5 |
| Bitstamp+Extended | 0.7 | 0.5 | 5.9 | 8.9 | 9.4 | 15.8 | 11.0 | 16.4 | 16.1 | 1.1 | 1.3 | 0.5 | 0.1 |
| Hyperliquid+Kraken | 0.0 | -2.2 | 2.1 | 1.0 | 1.0 | 0.6 | -0.3 | -1.3 | -0.7 | 0.3 | -1.5 | -1.6 | -2.8 |

Dec 1-5 excludes the exit charge on 12-06. Net 2x, annualised % of one-leg notional.

| Pair | P0 net 2x % | P1 net 2x % | Feb-Sep % | Dec-Jan % | P1 minus P0, points | Bootstrap 90% interval of the difference | P1 level, 90% interval | p one-sided | Holm p (m = 5) | Dec 1-5 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bitstamp+Hyperliquid (baseline, funding only, 10 coins) | +8.8 | -0.2 | +10.3 | +2.4 | -9.0 | -11.8 to -7.4 | -1.3 to +0.4 | 0.0002 | 0.0010 | -1.4 |
| Bitstamp+Kraken | +7.4 | +1.0 | +8.9 | +0.8 | -6.4 | -9.6 to -4.8 | -1.0 to +2.4 | 0.0002 | 0.0010 | +1.4 |
| Bitstamp+Aster | +9.8 | +0.8 | +11.9 | +1.2 | -9.0 | -11.4 to -7.1 | +0.2 to +1.7 | 0.0002 | 0.0010 | -0.5 |
| Bitstamp+Extended | +8.7 | +0.9 | +10.7 | +0.6 | -7.9 | -10.5 to -5.8 | +0.3 to +2.0 | 0.0002 | 0.0010 | +0.1 |
| Hyperliquid+Kraken | +0.0 | -1.6 | +0.3 | -1.2 | -1.6 | -2.4 to -0.6 | -2.2 to -0.8 | 0.0026 | 0.0026 | -2.8 |

P0 is 2025-12-05..2026-09-30 (299 days for the Kraken pairs, whose funding starts 2025-12-03), P1 is 2026-10-01..2026-11-30. Block bootstrap as in Q1 (14 days, 5,000 resamples, seed 7), Holm over the 5 pairs. The first three Bitstamp pairs also fall 6-9 points; **their P1 levels are +0.8 to +1.0, 90% intervals excluding zero for Aster and Extended only**.

| Pair | Period | Mean abs G | Coin-days with a position % | Sign persistence % | Mean signed G |
|---|---:|---:|---:|---:|---:|
| Bitstamp+Hyperliquid (baseline, funding only, 10 coins) | P0 | 15.2 | 76 | 88 | 4.4 |
| Bitstamp+Hyperliquid (baseline, funding only, 10 coins) | P1 | 8.1 | 53 | 77 | 0.2 |
| Bitstamp+Kraken | P0 | 13.9 | 68 | 87 | 1.0 |
| Bitstamp+Kraken | P1 | 9.2 | 45 | 79 | -1.7 |
| Bitstamp+Aster | P0 | 15.9 | 76 | 91 | 4.7 |
| Bitstamp+Aster | P1 | 9.0 | 56 | 79 | 2.3 |
| Bitstamp+Extended | P0 | 15.9 | 77 | 87 | 4.2 |
| Bitstamp+Extended | P1 | 9.4 | 56 | 77 | 3.4 |
| Hyperliquid+Kraken | P0 | 7.7 | 37 | 80 | -3.5 |
| Hyperliquid+Kraken | P1 | 7.0 | 33 | 74 | -2.1 |

| Pair | Coins | Observed days in overlap % | Whole window net 1x % | 2x % | 3x % | NW t (lag 10) at 2x |
|---|---:|---:|---:|---:|---:|---:|
| Bitstamp+Hyperliquid (baseline, funding only, 10 coins) | 10 | 98.4 | +8.21 | +7.07 | +5.93 | 6.23 |
| Bitstamp+Kraken | 10 | 97.5 | +7.24 | +6.16 | +5.08 | 6.32 |
| Bitstamp+Aster | 10 | 98.4 | +9.16 | +8.07 | +6.99 | 7.14 |
| Bitstamp+Extended | 10 | 98.1 | +8.42 | +7.23 | +6.04 | 6.20 |
| Hyperliquid+Kraken | 10 | 99.1 | +1.03 | -0.30 | -1.64 | -0.93 |

The whole-window nets reproduce Axis E's table (`api_atlas.md`: +8.14, +6.15, +7.25 for Aster, Kraken, Extended; here +8.07, +6.16, +7.23 on a window one day later with the exit charge).

**Reading.** All four Bitstamp pairs fall together: the four monthly series correlate 0.88-0.97 (Dec-Nov), and each loses 6-9 points of net between P0 and P1. A common drop that does not depend on which second venue is used points at the shared leg. Hyperliquid+Kraken on these liquid coins earned about 0 in every month (-2.2 to +2.1), so it has no rent here to lose; the lab's own Kraken rent sits in coins under $100k a day (`rent_theory.md` section 4), which this 10-coin set does not contain, and I did not test them. The three extra Bitstamp pairs add no information about the cause and no diversification: they are one bet. Access: the API answering is not legal access; Kraken is in the user's list, Aster's terms do not name France (R511) and Extended's status is not in `venue_access_fr_20261110.md`.

## 7. Q5. Decision

### 7.1 R551's forecast

R551's PREREG (`experiments/bitstamp_px_fwd/PREREG.md`, forecast section) gives P(PASS by look 3) = 0.20 = pi 0.35 x power 0.52 + 0.65 x 0.03, with a constant half-effect of 4.32%/yr and SE of 2.68 (180 days) and 1.88 (365 days). Its PASS needs 2x net above 0, NW t of 2.0 or more, both halves above 0, and the net after the ten best days above 0, at 180 or at 365 days; look 1 stops the lane when the 90-day net is at most 0 or the 5th percentile of its bootstrap is below -5%/yr.

**What changes.** The 8.64% that the forecast halves is a mixture: +12.8%/yr over the 242 days of Feb-Sep, +0.2% in Dec-Jan (58 days), +0.8% in Oct-Nov. The relevant question is not "is a 4.3% edge real" but "does the high regime come back, how soon and how big". The prior treats the days as one draw from a constant effect; the data show one low spell of 58 days, one high spell of 242 days, one low spell of 61 days and counting. I reproduce the PREREG's arithmetic with a regime model (all of these are my assumptions, labelled as such):

- q = P(the high regime returns within the year) = 0.33, range 0.2-0.5. For: one observed low-to-high switch after 58 days; Bitstamp's mean funding fell to -13% and -14% a year on 12-05 and 12-06. Against: the lab's decay rate (lambda 0.375 a year) and the fact that every fitted decay model over-predicted out of sample (`rent_theory.md` section 3.3); no proxy tells the regime; n is one cycle.
- If it returns: start on day 30 (weight 0.4), 120 (0.3) or 270 (0.3), lasting 240 days (the one spell seen; range 120-365), at 12.8%/yr (weight 0.5) or at half, 6.4%/yr (0.5, decay). Low regime 0.5%/yr.
- Same SEs and bivariate normal as the PREREG (correlation 0.70). Factor 0.65 for the halves and ten-best-days conditions (PREREG: 0.8; its own note says 0.5 is plausible). The arithmetic reproduces the PREREG's 0.52 for a constant 4.32%.
- **New against the PREREG:** look 1 is priced. The PREREG says it is "not priced in". With a low-regime 90-day mean of 0.5%/yr and SE 3.8, P(survive look 1) is 0.42.

| Scenario (net 2x, %/yr) | Weight given High returns | Mean over 90 d | Mean over 180 d | Mean over 365 d | P(survives look 1) | P(pass at look 2 or 3, given it survives look 1), factor 0.65 | x survival |
|---|---:|---:|---:|---:|---:|---:|---:|
| High starts day 30, lasts 240 d, 12.8%/yr | 0.20 | 8.7 | 10.8 | 8.6 | 0.98 | 0.648 | 0.632 |
| High starts day 30, lasts 240 d, 6.4%/yr | 0.20 | 4.4 | 5.4 | 4.4 | 0.80 | 0.456 | 0.365 |
| High starts day 120, lasts 240 d, 12.8%/yr | 0.15 | 0.5 | 4.6 | 8.6 | 0.42 | 0.647 | 0.273 |
| High starts day 120, lasts 240 d, 6.4%/yr | 0.15 | 0.5 | 2.5 | 4.4 | 0.42 | 0.412 | 0.174 |
| High starts day 270, lasts 240 d, 12.8%/yr | 0.15 | 0.5 | 0.5 | 3.7 | 0.42 | 0.317 | 0.134 |
| High starts day 270, lasts 240 d, 6.4%/yr | 0.15 | 0.5 | 0.5 | 2.0 | 0.42 | 0.121 | 0.051 |
| High never returns (Low mean 0.5%/yr) | 1 - q | 0.5 | 0.5 | 0.5 | 0.42 | 0.041 | 0.017 |

P(PASS by look 3) = q x [sum of the six weighted rows] + (1 - q) x 0.017 = 0.33 x 0.294 + 0.67 x 0.017 = 0.097 + 0.011 = **0.108**.

| q = P(High regime returns within the year) | High spell length, days | P(PASS by look 3), factor 0.8 | factor 0.65 | factor 0.5 | P(PASS at look 2), factor 0.65 | P(FUTILITY_NULL at look 1) |
|---|---:|---:|---:|---:|---:|---:|
| 0.2 | 120 | 0.073 | 0.059 | 0.045 | 0.043 | 0.54 |
| 0.2 | 240 | 0.089 | 0.072 | 0.056 | 0.048 | 0.54 |
| 0.2 | 365 | 0.094 | 0.076 | 0.059 | 0.048 | 0.54 |
| 0.33 | 120 | 0.106 | 0.086 | 0.066 | 0.064 | 0.52 |
| 0.33 | 240 | 0.134 | 0.108 | 0.083 | 0.073 | 0.52 |
| 0.33 | 365 | 0.142 | 0.115 | 0.088 | 0.073 | 0.52 |
| 0.5 | 120 | 0.150 | 0.122 | 0.094 | 0.093 | 0.49 |
| 0.5 | 240 | 0.191 | 0.156 | 0.120 | 0.105 | 0.49 |
| 0.5 | 365 | 0.204 | 0.165 | 0.127 | 0.105 | 0.49 |

**P(R551 passes by look 3), as I would write it today: 0.11** (0.05-0.20 over q, spell length and the 0.5-0.8 factor), against 0.20 registered. **P(PASS at look 2): 0.07** (registered 0.11). **P(FUTILITY_NULL at look 1): about 0.5**, against about 0.13 implied by the PREREG. If look 1 is not priced the central value is 0.17. This is a lower number than registered because of three things in the data: the mean is a mixture, the lane stops early if the low regime lasts, and the low regime has already run 67 days.

**Not an update.** The crash week, by itself, moves nothing: 6 days with a standard error of 19 points a year.

### 7.2 Is a regime-conditioned entry a coherent new design?

Two versions.

1. **Gate on a leverage-demand proxy (what the question names).** Not coherent on this evidence. Section 5.1 shows the proxies had the same values in Feb-Sep and Oct-Dec; a gate on any of them would have stayed on through Oct-Nov. Hyperliquid funding above the floor, 30-day vol, 30-day return, Hyperliquid open interest and Bitstamp volume each fail to separate the regimes at R2 of 5% or less.
2. **Gate on the measured gap.** Coherent. The rent is the thing the theory says to measure, and the gap already carries the regime.

**Rule (GATE, not run).** For each axis day d, L_d is the mean over the 12 coins of |trailing 14-day mean of G| x 365, using days up to d-1 (R549's `trailing_mean`, already computed). Gate ON when L_d is at least 12%; OFF when L_d is below 9%; between 9% and 12% keep the previous state. When ON, apply R550's rule unchanged (14-day sign, 5% threshold, 10 slots, 6.5 bp x 2 cost); when OFF, flat, with the exit cost charged. The thresholds are not tuned: 12% is the 5th percentile of L from 2026-02-15 to 09-30 (11.9%) and 9% is above L's Oct-Nov mean (7.1%) and Dec-Jan mean (7.9%). On the seen data L averaged 15.6% in Feb-Sep, 7.1% in Oct-Nov and 7.7% on 12-01..06, so any threshold in 10-12% separates the regimes; that is by construction post hoc.

**Value ceiling, from seen numbers.** Net in the low state was +0.8%/yr (P1) against the 4.13% bill on the stake (capital equals one-leg notional at 2x leverage). Avoiding the low state gains (4.13 - 0.5) x 0.33 of the time = **+1.2%/yr**, plus about 2%/yr venue-failure exposure (the lab's figure) x 0.33 = +0.7%, minus the 14-day signal lag at each low-to-high switch (14 days of the 12.3 points of regime contrast = 0.47 points per switch, one switch a year) = **about +1.4%/yr on the stake, range 0.3-2**. A 365-day read has a standard error of 1.9%/yr. The gate does not create an edge: ungated net in the low state is about 0, not negative. Its value is saved capital and risk.

**The one decisive test (not run).** On R551's own forward days, with no new fetch: split R551's daily 2x net by the gate state computed from the days before. H1: mean net on gate-ON days exceeds mean net on gate-OFF days by at least 4 points a year (one third of the seen 12.3), NW lag-20 t of 2 or more, one-sided, at least 120 days in each state; otherwise INCONCLUSIVE, never NULL. The 120-day floor comes from the standard error: with the daily SD of 13 bp, a contrast between two 60-day states has SE 8.7 points and between two 120-day states 6.1, so even the seen contrast (12.3) reaches t of 2 only at about 120 days each. The chance that both states reach 120 days in the first 365 is about one in four (assumed). So the test can only run at look 3.

**Recommendation.** The gate is a descriptive line in R551's look reports ("net by gate state"), computed from data the look already fetches, and costs nothing. It should be written down before look 1. I did not edit the PREREG. It is not a case for a new lane.

### 7.3 The owner's priority

- **Money: none.** At the P1 level the trade earns less than the bill (0.8% against 4.13%) before venue risk. A stake of EUR 10k at 2x: 12.8% in the high regime is EUR 1,280 a year, the bill is EUR 413, excess EUR 867. With the high regime on about 22% of the next year (0.33 x 240/365) the expected excess is about EUR 190, and a 2%/yr venue-failure charge is EUR 200. Expected value is about zero (assumed numbers).
- **Time: none beyond R551.** Leave R551 as it is. It reads at look 1 on 2027-03-07, and there is about a 50% chance it stops there.
- **Bitstamp is one bet.** The four Bitstamp pairs are not four lanes. Do not queue Bitstamp+Kraken, +Aster or +Extended as separate rounds; if the Bitstamp state returns, they all return.
- **The open question is on the Bitstamp side, and it is cheap.** What makes Bitstamp's funding one-sided for months (Feb-May negative, Aug-Sep positive) and then two-sided is not in the Hyperliquid-side proxies. The funding formula is unverified, 65% of December-January prints were exactly zero, and Bitstamp's BTC perp notional rose 6 times and ETH 5 times between September and November. The recorder files now in the working tree (untracked: `scripts/record_bitstamp_ticks.py`, `experiments/bitstamp_print_v1/`) are the right place to look, and a formula read (what feeds the premium, what clamps it) comes before more regressions.

## 8. What was not checked (weakest links)

- **Selection on the outcome.** P1 was picked because the net collapsed. The Q1 and Q4 p-values describe the periods, not a mechanism.
- **Bootstrap with few blocks.** P1 is 61 days, about four 14-day blocks. Intervals are read, p floors are not.
- **Bitstamp's funding formula and unit are unverified**, and the Jan-to-Feb change in the share of zero prints is unexplained.
- **Q3 has about 10 independent weeks** for mean abs G. A null here is a non-result. The proxies are correlated with each other (a with open interest 0.68). Open interest is third party (DefiLlama), in USD, and not checked against Hyperliquid's own.
- **Same-week regressions of the gap on funding are partly mechanical.**
- **Q4 uses a flat 6.5 bp cost** for all pairs and 10 liquid coins. Hyperliquid+Kraken's lab rent sits in thin coins, not tested. Kraken's funding history is one year. Reachability from France was not checked for Aster and Extended.
- **Q5.** q, the spell length, the high-regime size and the 0.65 factor are mine. SEs are the PREREG's, not re-estimated; the daily SD in the low regime may be lower than the PREREG's implied value, which would make look 1 less likely to stop the lane. The look-1 rule is approximated as "mean at most 1.25%/yr".
- **ENA.** Treated as in R550 (earns nothing). With its stray bars the crash week reads -14.2%/yr.
- **Dec 1-6 is 6 days.** No claim about the crash regime.

## 9. Recipe (scratch deleted)

- Engine: `import scripts.run_bitstamp_px as RP`; `RP.verify_before(RP.Layout(RP.ROOT))` returns the pinned blobs and the engine; `RP.evaluate_px(eng, series, px, coins, start, end)` for the R550 rule on any window; `eng.gap.evaluate(series, coins, start, end)` for any pair, with `series[c] = {"bs_sum": {day: (sum, n, ok)}, "hl_sum": ..., "bs_prints": {}}` built by `eng.gap.aggregate(times_s, values, prints_per_day)` for each venue.
- Extension: append Hyperliquid rows with `time` after the last pinned row to `hl_funding/<COIN>.csv` bytes, and Bitstamp and Hyperliquid daily bars opened 11-30..12-05 to the pinned bar files (in memory only); drop Bitstamp ENA bars from 11-30 on.
- Endpoints: Bitstamp `/api/v2/funding_rate_history/<c>usd-perp/` and `/api/v2/ohlc/<c>usd-perp/` and `/ohlc/btcusd/`; Hyperliquid `/info` `fundingHistory` and `candleSnapshot`; Kraken `/derivatives/api/v4/historicalfundingrates?symbol=PF_<XBT|ETH|...>USD` (field `relativeFundingRate`); Aster `/fapi/v1/fundingRate?symbol=<C>USDT`; Extended `/api/v1/info/<C>-USD/funding` (field `f`, `T`; pages go back by `endTime`); Deribit `get_volatility_index_data`; DefiLlama `/summary/open-interest/hyperliquid` (`totalDataChart`).
- Bootstrap: moving blocks (Q1, Q4: 14 days on daily sums or daily nets; Q3: 4 weeks on rows), 5,000 resamples, seed 7. One-sided p = (count + 1) / 5,001.
- Holm: sorted raw p, (m - rank) x p, running maximum. Q3 headline p is the larger of the HAC (normal) and bootstrap p.
- Q5 arithmetic: `multivariate_normal` with correlation 0.70, means m/SE at 180 and 365 days, look-1 survival as P(mean at least 1.25%/yr) with SE 3.8.
- Day clock: the bar opened on d-1 is the price at axis day d; a Bitstamp print stamped 00:00:01 belongs to the day it ends. Q3's weekly predictors: values of the prior Mon-Sun week, or the 30-day BTC statistic as of Monday 00:00.

