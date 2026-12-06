# A quantitative theory of rents: where the next payer is and how fast it decays (axis D, 2026-12-06)

Code: `lab/rent.py` (pure functions) and `tests/test_rent.py` (20 tests, all pass). Everything else in this page was
computed in a scratch directory that is deleted, so the recipe for each number is written beside it. Nothing here
touches the registry, a PREREG or `data/`, and no order is implied.

## 0. Result in one screen

**Model (binding branch, from He-Manela-Ross-von Wachter's Appendix G, plus an entry rule that is mine):**

```
demand for leveraged exposure      Qd = theta - eta R                                (HMRW eq. 70)
arbitrage supply                   X  = min{ Lam (R - k), W/m }                      (HMRW eq. 72)
clearing, slack / binding          R  = (theta + Lam k)/(eta + Lam)  |  (theta - W/m)/eta   (HMRW eq. 73)
entry (mine)                       dW/dt = (k0 + k1 W) max(R - h, 0)
excess rent E = R - h, binding     E(t) = E0 (1+c) e^{-rho t} / (1 + c e^{-rho t})
                                   c = (K - W0)/(W0 + k0/k1),  rho = k1 K'/(m eta),  K = m(theta - eta h),  K' = K + k0/k1
half-life                          t_1/2 = ln(2 + c) / rho        (c = 0: ln 2 / rho;  k1 = 0: ln 2 / lambda, lambda = k0/(m eta))
capacity of a small account        Q* = ADV ((R_H - c_fee)/(n Y sigma))^2 ;  Q_opt = (4/9) Q*
present value after decay          PV = R0 (1 - e^{-(lam+r)T})/(lam+r) - bar (1 - e^{-rT})/r,  T = ln(R0/bar)/lam
```

**What the lab's own record says (calibration, seen data):**
- Pooled decay rate of the design-gap family, exponential in the level: **lambda = 0.375 a year (SE 0.076)**, which is
  31% a year and a **half-life of 1.85 years (1.5 to 2.3 at one SE)**. This reproduces the lab's "-30% a year". The three
  floorless-venue sleeves (Bitfinex 0.51, Deribit 0.30, Kraken 0.55 with SE above 0.5) are statistically one rate
  (Q = 1.8 on 2 df).
- **Out of sample, every fitted decay model over-predicts.** Fitted on non-Kraken pairs up to end-2024, the models predict
  0.25-0.51 %/month for 2025 to October 2026 against 0.04 realized (cutoffs at end-2023 and mid-2024 miss the same way).
  "Keep half" had the lowest error at two of three cutoffs and was within 0.03 of the best (a linear sleeve model)
  at the third. October 2026 was a surprise: models fitted through September predicted +12.4%/yr for the twelve-pair
  portfolio and +29-35%/yr for the Kraken sleeve; the data gave +1.3% and +6.7%.
- **Cross-coin test of the theory (R549/R550, 12 coins): right sign, not significant.** Mean |G| against Bitstamp
  median daily notional: Spearman -0.45 (p 0.14 two-sided, 0.069 one-sided by permutation), log-log slope -0.13
  (SE 0.10), leave-one-out slopes -0.08 to -0.16. The root-impact elasticity of -0.5 is rejected (t 3.7). The lab's
  Kraken volume buckets show the shape the kinked model predicts: +0.70 and +0.40 % of book per universe coin below
  $100k a day, +0.016 and -0.001 above it.
- **A common drop in October-November 2026** hit the Kraken sleeve, the portfolio and Bitstamp while the lab's regime variables pointed up
  (section 3.6). Bitstamp-Hyperliquid at 2x cost earned +11.2, +9.9, +13.5 %/yr in the first three quarters of 2026
  and +0.2 %/yr in 1 October-30 November. R550's reported halves (+9.3/+8.0) hide it.

**Ranked rent map (risk-weighted present value at EUR 10k, central lambda 0.38; full table in section 6).** P is the
lab's own forecast probability, not mine.

| Rank | Payer | R0 now, % of one-leg notional at real cost | PV at EUR 10k (unweighted / weighted) | Gone for the owner (central / fast) |
|---|---|---|---|---|
| 1 | Weekend fade, trade.xyz and Lighter US-stock perps (R462, R465, R530) | 15.9 bp an event, unhedged | 3,316 / 1,194 (P 0.36) | 2031-08 / 2028-12 |
| 2 | Kraken sleeve, four pairs on thin coins (R508, R525) | 12.1 | 427 / 192 (P 0.45) | 2028-12 / 2027-10 |
| 3 | Kraken + Hyperliquid, the one pair the lab would stake (A1) | 7.9 | 73 / 33 (P 0.45) | 2027-11 / 2027-04 |
| 4 | Bitstamp-Hyperliquid (R549, R550), 6-month level at 2x | 7.9 (last 2 months 0.2) | 78 / not weighted | 2027-11 / 2027-04 |
| 5 | Deribit sleeve (four pairs) | 1.0 | 0 | already below the bar |

Bitfinex's sleeve is inverted (-10.3) and the Asia-close fade (R468) is at zero in its second sample. Rank 1 is
fragile: its sample B is six weekends (p 0.59), the trade is unhedged, and it uses 3x leverage against 1.5x for the
carry rows. Section 6 says what changes if that is equalized.

**Three new candidates** (grep of `registry/methods.csv` and `docs/` found none; section 7 has the falsifiable
predictions): (1) the lender side of Bitfinex's peer-to-peer margin-funding book; (2) the lender side of equity
borrow (hard-to-borrow shares); (3) the cross-venue spot premium on small tokens between EEA exchanges. None can be
priced from held data. They are unranked.

## 1. What the sources say (read from legal copies; pages are PDF pages, printed pages in brackets)

| Source and copy | What it gives this model | Where |
|---|---|---|
| He, Manela, Ross, von Wachter, arXiv 2212.06888, draft of Sept 2026 | **The model itself.** End users demand leverage, Qd = theta - eta R. Arbitrageurs supply min{Lam (R-k), W/m}. "let Wt denote the capital available to arbitrageurs and m the amount of margin required per dollar of intermediated notional". The deviation is kinked in theta. With capacity binding, dR/d(W/m) = -1/eta. As Lam grows R tends to k: "the equilibrium deviation approaches the cost floor k". Time trend: "approximately 22 percentage points per year". Portfolio margin on Binance (2022-04-20) cut mean \|rho\| by 3.3 to 7.8 points (Table 11, HAC t -1.7 to -4.1) | App. G eq. 70-76, PDF p.106-108 [105-107]; trend PDF p.49 [48]; Table 11 PDF p.51 [50] |
| Gromb-Vayanos, "Limits of Arbitrage: The State of the Theory" (2010), authors' copy | Risk-limited price of liquidity: p_A - d = alpha sigma^2 (1-rho^2) u, linear in the demand shock u (eq. 7, p.9). Margin-limited: the law of one price holds only if W >= 2\|u\| eps (eq. 17): "Arbitrageurs can enforce the law of one price if their wealth W1 is large relative to the demand shock u". The same model needs outside demand to be elastic (p.18) | PDF p.10 and 18 [9, 17] |
| Gromb-Vayanos, JFE 2002 (authors' copy) | Prop. 1: constraint slack if w0 >= 2 delta u0/mu, otherwise "the financial constraint binds in all periods"; wealth compounds at the wedge's convergence rate, w_{t+1} = w_t /(1 - (phi_t - phi_{t+1})/delta). This is my k1 W term | PDF p.15 [14], eq. 7-9 |
| Gromb-Vayanos, JF 2018 "Dynamics of Financially Constrained Arbitrage" (authors' copy) | Prop. 4 (eq. 33-34): W_{t+1} = beta (1+r)/(1 - Pi_t) W_t; Pi_t falls in W_t and is convex. Prop. 6 (eq. 35-36): W and Pi converge monotonically to a steady state with Pi = 1 - beta(1+r) > 0, so the rent does not go to zero while arbitrageurs consume. "Dynamics are self-correcting" | PDF p.27-30 [26-29] |
| Shleifer-Vishny, JF 1997 (Stanford course copy) | Capital flows follow past returns: "performance based arbitrage". This is my k0 term and it implies a lag | PDF p.3 [37] |
| Duffie, "Slow-moving capital", JF 2010 presidential address (author's copy) | **No closed-form recovery time.** It has a fraction available to absorb a shock, 1 - q + q/k = 0.225 at q = 0.8, k = 32 (p.17), numerical price paths (Figs. 5-6), and qualitative statements: "capital mobility is a highly endogenous property of financial markets" (p.4); the half-life of a reversal falls with the search rate (p.7, from Duffie-Garleanu-Pedersen 2007); intermediaries have "greater incentive to move the capital of investors when the difference in the risk premia across markets is larger" (p.8). The brief's "explicit recovery-time formula" is not in this paper | PDF p.4, 7, 8, 17 |
| Duffie-Strulovici, NBER w17296 (NBER) | The explicit capital-mobility model. Speeds of adjustment are "increasing in the degree to which capital is imbalanced" (abstract), so decay is state-dependent, which is the logistic. Prop. 5: no intermediation inside a band of capital ratios [1/T, T], with T <= 1 + c(r+2 eta)/(q k): a wedge persists inside the band, which is my hurdle h | PDF p.2, 16-17 [15-16] |
| He-Krishnamurthy, "Intermediary Asset Pricing", NBER w14517 (NBER) | A calibrated recovery: "the half-life of the risk premium back to the unconditional average risk premium is 8 months" from a 12% premium; 11 months from 10%. Half-life depends on the starting premium, as the logistic says | PDF p.4 |
| Brunnermeier-Pedersen, NBER w12939 (NBER) | Margin m rises with volatility and illiquidity; without one financier "the portfolio margin constraint coincides with position-by-position margins" (p.10). This is why m is high for a two-venue pair, the barrier of the design-gap family | PDF p.12 |
| Toth et al. 2011 (arXiv 1105.1694), Bucci et al. 2019 (arXiv 1811.05230) | Delta(Q) = Y sigma sqrt(Q/V); "The numerical constant Y is of order unity"; exponent "delta in the range 0.4 to 0.7"; average price paid is about 0.6 to 2/3 of the final impact (p.12). Bucci: "crossover between a linear market impact regime and a square-root regime as a function of the volume of the order", at a participation rate that falls like T^-1/2 | Toth PDF p.2, 12; Bucci PDF p.1 and Fig. 2 |
| Almgren-Chriss (author's site copy) | Linear temporary impact and linear permanent impact; the cost of a fixed horizon is quadratic in size. Used only to bound the linear regime for very small orders | PDF p.8, 14 |
| Kyle 1985 | Linear impact, lambda = sqrt(Sigma0)/(2 sigma_u) in the single auction. **Not read from the paper:** my copy is a scan with no text layer, so the formula is quoted from a secondary summary (tradermaths.com glossary) and unchecked | not page-checked |
| Pastor-Stambaugh, JPE 2003 (NBER/Chicago copy) | "Stocks with higher liquidity betas exhibit higher expected returns": liquidity risk is priced, so the "risk premium" part of a rent (the slack branch) has a market-wide component, which the lab sees as the common fall in all sleeves | PDF p.3 [644] |
| McLean-Pontiff, JF 2016 (a third-party host's copy, unofficial) | Returns are "58% lower post-publication" and 26% lower out of sample. Average monthly returns 0.582 in sample, 0.402 out of sample before publication, 0.264 after (p.10). Declines are larger where arbitrage is cheaper. "We are unaware of theories on how long the decay should take or on the functional form of the decay" (p.10): the functional form below is a choice, not a finding | PDF p.1, 4, 6 [5, 8, 10] |
| He-Manela, JF 2016 "Information acquisition in rumor-based bank runs" (NBER w18513) | Read in the brief's list. It is about depositor runs. Its only use here is the speed of a withdrawal wave (capital leaving), which matters for the downside of W (a capital shock), not for the decay of rents. I did not use it | not used |

Corrections to the brief: (a) Duffie 2010 has no explicit recovery formula, see above. (b) The brief's
R = c0 theta/(1 + W/(m theta)) is not in HMRW or Gromb-Vayanos. HMRW's rent is linear in theta and kinked, and GV's
risk-limited rent is linear in the shock (eq. 7). The brief's form gives a rent that grows with theta squared at
large W and has no source. I use HMRW's.

## 2. The model, and which parts are whose

1. **Theory (sources).** The static clearing in HMRW eq. 73. Two branches. *Slack:* R = (theta + Lam k)/(eta + Lam),
   where entry of risk capacity (Lam) lowers R towards the cost floor k (HMRW eq. 74). *Binding:* R = (theta - W/m)/eta,
   so R falls by 1/eta per unit of W/m (eq. 75), and a lower margin m acts like more W (the Binance portfolio-margin event).
   The two branches meet continuously at lam (R - k) = W/m (tested in `tests/test_rent.py`).
2. **Mine: the entry rule.** `dW/dt = (k0 + k1 W) max(R - h, 0)`.
   - k1 W is retained earnings: Gromb-Vayanos 2002 and 2018 compound wealth at the arbitrage return.
   - k0 is outside capital that chases past returns: Shleifer-Vishny.
   - h is the arbitrageurs' hurdle. In the lab's metric it is unidentified, because the books reach 0 and, for Bitfinex,
     go negative, which a hurdle above 0 would not allow.
3. **Derivation (binding branch).** E(W) = R - h = (K - W)/(m eta) with K = m (theta - eta h), the capital at which the
   rent is gone. Put s = k0/k1, W' = W + s, K' = K + s. Then
   `dW'/dt = (k1/(m eta)) W' (K' - W')`, a logistic equation. Its solution is `W'(t) = K'/(1 + c e^{-rho t})` with
   `c = (K - W0)/(W0 + s)` and `rho = k1 K'/(m eta)`. So `E(t) = (K'/(m eta)) c e^{-rho t}/(1 + c e^{-rho t})`, which
   in terms of E0 is the formula in section 0. Setting E = E0/2 gives `x = e^{-rho t} = 1/(2 + c)`, hence
   `t_1/2 = ln(2 + c)/rho`. For the fraction q: `t_q = ln((1 + c - q c)/q)/rho`.
4. **Consequences that can be checked in the data.**
   - Entry by constant inflow only (k1 = 0): E decays as e^{-lambda t}, lambda = k0/(m eta). Half-life ln 2 /lambda,
     proportional to the margin m and the demand elasticity eta, inversely to the inflow speed k0.
   - A young rent (c large, little capital in it yet) has a long lag: half-life ln(2 + c)/rho. With rho = 0.38, c = 0, 1, 3, 10
     gives 1.8, 2.9, 4.2, 6.5 years. The Kraken sleeve earned 28.6, 26.4, 34.8, 15.8 %/yr (1x, by quarter from
     2025-12): flat, then down. That fits a lag. It is four points and proves nothing.
   - He-Krishnamurthy's half-life depends on the starting premium (8 against 11 months). In the logistic it depends on c, hence on E0.
   - The rent must be higher where W/m is lower: thin coins, isolated margin (58 of R462's 72 markets), no netting across two venues.
5. **Closed-form checks (the tests).** Closed form against a fourth-order Runge-Kutta integration of the capital
   equation, to 1e-5, on four parameter sets (young, old, pure proportional, mostly constant inflow); half-life
   against the numeric path; limits (c to 0, k1 to 0, Lam to infinity); PV by quadrature; Q* gives zero profit and
   Q_opt = 4/9 Q* maximizes profit.
6. **What the theory does not give.** The speed k0, k1 and the product m eta cannot be separated from rent data. Only
   rho, c and the level are identified. The slack branch does not decay with W in HMRW's static model except through Lam;
   the lab's data cannot tell which branch a pair is on.

## 3. Calibration on the lab's record (everything here is seen data)

Data: R525's and R535's per-pair daily nets at 1x, 12 floorless-by-floor pairs, 2021-01-22 to 2026-11-16
(`experiments/gap_breadth_ext_v1/results/pair_daily_net_1x.csv`, which reproduces R525 to 1e-16 up to 2026-09-29).
Months with at least 20 live days: 498 pair-months (October 2026 included, November's 16 days excluded). BTC daily
closes from Bitstamp's public API stand in for the lab's Binance hourly file: with them, the lab's panel
regression (`scripts/check_gap_trend.py`) comes out at trend -0.225 (t -5.81), and -0.184 (t -5.24) with regime,
past-120-day coefficient +0.777 (t +4.91), the same figures as `reflection_20261125_trend.md` §4.

### 3.1 Number of fits (read this before the results)
- Specifications compared on the full sample: 4 pooled (exponential or linear level, clock from sleeve start or calendar),
  plus 12 pair-level exponentials.
- Out of sample: 3 cutoffs x 7 models = 21 fits; 4 more for the October 2026 check.
- Cross-coin: 4 outcome measures x (Spearman, Pearson), 4 regressions, 12 leave-one-out slopes, 1 subset, 1 permutation test.
- Resampling fits, not counted as trials: 300 month-cluster bootstrap refits of the pooled model (seed 7) and about
  2,300 for the pair level (200 draws, seed 11).
- The cross-coin test and the pair-level choices were designed after I had seen the per-coin results in R549/R550's
  FINDINGS, so none of this is a pre-registered test.

### 3.2 Hierarchical decay rate (exponential in the level, regime terms common)
Model: r_pt = L_p exp(-lambda_s tau) + g'x_t, with x_t = BTC past-120-day return, the month's return and volatility.

| Sleeve | lambda (a year) | bootstrap SE | pairs | months |
|---|---|---|---|---|
| Bitfinex | 0.511 | 0.13 | 4 | 41-69 each |
| Deribit | 0.299 | 0.095 | 4 | 41-55 each |
| Kraken | 0.548 | not identified (pair-level SE 0.59-0.82) | 4 | 11 each |

- Pair-level rates, shrunk by DerSimonian-Laird empirical Bayes: Q = 11.3 on 11 df, so the between-pair variance is
  0.0008 (tau 0.03). Pairs inside a sleeve are not distinguishable. The shrunk pair rates are Bitfinex 0.50-0.52,
  Deribit 0.28-0.29, Kraken 0.59.
- Across sleeves, weights 1/SE^2 (Kraken SE set to 0.6): pooled lambda 0.375, SE 0.076, Q = 1.8 on 2 df (p 0.40), so
  complete pooling. Half-life 1.85 years; annual decay 31%.
- The lab's -30% was a linear trend measured against the mean. A linear-in-level model fits better here (AIC -209.2
  against -191.5 for the exponential with the same 18 parameters), because three sleeves reach zero or below. The
  exponential is kept because it needs no zero crossing for the PV formula, and it is the form the ODE gives near the bar.
- **Bitfinex and Deribit hit the floor.** Bitfinex's sleeve earned -13.5%/yr in the last 47 days
  (`gap_breadth_ext_v1/FINDINGS.md:26`). The model has no negative rent. This is a gap of the model, not a result.

### 3.3 Out of sample: fit on the early window, predict the later one
Non-Kraken pairs with at least 18 months before the cutoff (6, 6, 8 pairs); realized regime used in the forecast.
Mean monthly net, % (prediction; RMSE across pairs of the B-window mean):

| Cutoff | Realized B mean | No decay | Exp. pair | Exp. sleeve | Lin. sleeve | Exp. pooled | Lin. pooled | **Keep half** |
|---|---|---|---|---|---|---|---|---|
| 2023-12 | 0.253 | 0.789 (0.551) | 0.622 (0.446) | 0.624 (0.436) | 0.514 (0.425) | 0.789 (0.551) | 0.789 (0.551) | **0.395 (0.188)** |
| 2024-06 | 0.125 | 0.625 (0.513) | 0.529 (0.449) | 0.542 (0.461) | 0.425 (0.431) | 0.572 (0.458) | 0.534 (0.421) | **0.312 (0.215)** |
| 2024-12 | 0.040 | 0.512 (0.532) | 0.392 (0.423) | 0.379 (0.390) | 0.254 (0.267) | 0.371 (0.394) | 0.252 (0.290) | **0.256 (0.296)** |

- The rate is bounded to lambda >= 0 (an unbounded fit extrapolated growth). Pooled rates equal "no decay" at the first
  cut because the bounded fit put them at zero.
- "Keep half" has the lowest RMSE at the first two cutoffs; at the third the linear sleeve model (0.267) and the linear
  pooled model (0.290) are at or below it (0.296). The ratio of realized to no-decay prediction is 0.32, 0.20, 0.08 as the forecast horizon shortens (1.5, 1.1, 0.8
  years). A constant lambda cannot produce that. Decay speeds up over 2025-26. The logistic does this (slow, then fast);
  the exponential does not. This matches the lab's R541 realized shrink of 0.37-0.56 and McLean-Pontiff's 26% to 58%.
- **Kraken, out of the other sleeves.** Take Kraken's first six months (Dec-May) and predict June-October with lambda
  from Bitfinex/Deribit. After removing the regime term, the realized ratio is 0.89 (implied lambda 0.25). The
  prior rates predict 0.79 to 0.88. Predicted raw level 2.14 (lambda 0.36) or 2.00 (0.51) against 2.25 %/month
  realized. That works, with four pairs that are one sleeve and one prior.
- **October 2026** (a month after the fit window, already seen by R535). Fit through September, predict October:
  twelve-pair equal weight 12.4%/yr (range 11.9-12.9 across four models) against 1.3% realized; Kraken sleeve 28.9-35.1%
  against 6.7%. The fitted models miss it by a factor of about 6.
- R535's frozen window gives the same in the lab's terms: 47 days, +0.82%/yr, 95% interval -5.7% to +7.4%
  (`gap_breadth_ext_v1/FINDINGS.md:15`). "-30% a year" predicted +6.0% for that window (same file), z 1.55.

### 3.4 Bitstamp-Hyperliquid (R549, R550)
Quarterly 2x net, annualized on one-leg notional (`bitstamp_px_v1/results/portfolio_daily.csv`): 2026 Q1 +11.2, Q2
+9.9, Q3 +13.5, 1 Oct-30 Nov +0.2 (3x: -2.3). Monthly: +6.8 (Jun), +14.5, +19.3, +6.8, -0.3 (Oct), +0.8 (Nov). Gross
funding earned fell from 10-20%/yr (Mar-Sep) to 4.2-5.5 (Oct-Nov). R550's reported halves, +9.28 and +8.00
(`bitstamp_px_v1/FINDINGS.md:10`), average over this. An exponential fit to the twelve monthly points gives
lambda 0.16 with an iid SE of 0.93, which says nothing. The halves give 0.43 and are as uninformative.

### 3.5 Weekend and closed-window fades (R462, R465, R468)
| Round | Sample A | Sample B | Sample C | B/A |
|---|---|---|---|---|
| R462 xyz, 76 markets | +42.4 bp (18 weekends, p 0.002) | +36.2 (6 weekends, p 0.59) | n/a | 0.85 |
| R465 Lighter | +45.3 (p 0.005) | +35.6 (p 0.53) | -1.3 (8 earlier weekends, p 0.97) | 0.79 |
| R468 Asia close | +87.8 (65 days, p 0.034) | +9.5 (41 days, p 0.71) | n/a | 0.11 |

Sources: `xyzwknd_v1/FINDINGS.md:30`, `ltwknd_v1/FINDINGS.md:39-41`, `asiaclose_v1/FINDINGS.md:21-22`. From the
p-values, B's standard error is 53-62 bp for R462 and R465, so the B/A ratio has an SE above 1.2 and **lambda for the
family is not identified**: the ratios range from "no decay in 0.34 years" to "90% gone in 0.3 years". C is earlier
than A and flat, because Lighter's oracle had no overnight session before mid-2026 (R465's own finding). So the rent
*appeared* when a barrier formed. A rent can be created by a rule change as well as destroyed by capital.

### 3.6 The October-November drop is not in the regime variables
For October and November 2026 the fitted regime contribution is +0.10 and -0.06 %/month (past-120-day return +0.23, +0.21),
about 1 point a year. The observed fall is 6 to 15 points a year in the Kraken sleeve (26.1 in the last six months,
15.8 in the last 77 days, 10.9 in the last 47), the equal-weight portfolio (+0.8) and Bitstamp (+0.2 at 2x). In the
model a fall of this size and speed is a drop in theta (leveraged longs liquidated: BTC fell 27% in log terms in November), which
moves R to the slack branch at once with no change in W. That is a reading of one episode, not a test. A capital step
(new arbitrage entry) fits as well, and so does a data or venue-rule change that I have not checked.

### 3.7 The registry cannot give a decay rate per family
`registry/rounds.csv` has no effect size. 327 of 330 rows have a date, all between 2026-10 and 2026-12, and carry's
decided rounds are 9 (5 pass) in October and 8 (7 pass) in November. A pass share measures the lab's search, not a
rent. I did not fit it. A per-family decay needs a numeric effect column per round; the notes column has "%/yr" in
48 rows and no fixed format.

## 4. The cross-coin test (R549/R550: 12 coins, 2025-12-05 to 2026-11-30)
Unit: coin. ENA is excluded (4 Bitstamp bars, all-zero funding prints, `bitstamp_gap_v1/FINDINGS.md`). Liquidity is
the median Bitstamp daily notional (`bitstamp_px_v1/results/coin_days.csv`), rent is mean |G| x 365 (G = Hyperliquid
minus Bitstamp daily funding). Prediction: rent falls in W/m, and W is larger where liquidity is deeper.

| Measure of rent | Spearman with ADV | p (two-sided) | Pearson, log-log |
|---|---|---|---|
| mean \|G\| | -0.45 | 0.138 | -0.39 (p 0.21) |
| mean \|14-day trailing G\| | -0.42 | 0.175 | -0.36 (p 0.25) |
| gross funding earned by the rule | -0.19 | 0.56 | -0.21 |
| 2x net from R550's FINDINGS | -0.38 | 0.23 | -0.35 |

- Permutation test of the Spearman, one-sided: p 0.069. Log-log slope -0.132 (SE 0.099). Leave-one-out slopes
  -0.162 to -0.079. Without the three Hyperliquid-native coins (HYPE, TAO, ASTER): Spearman -0.60 (n 9, p 0.088).
- Adding the coin's daily volatility: ADV slope -0.04 (t -0.4), volatility +1.17 (t 1.9), R2 0.39. The risk-limited term
  of Gromb-Vayanos eq. 7 (rent rising in sigma^2) fits at least as well as the capital term here.
- **What it says.** The ADV coefficient or rank correlation is negative in every specification I ran, and none is significant at 5%. A power law with the
  root-impact elasticity of -0.5 is rejected (t 3.7), and so is -1 (Kyle). A weak slope is what the model predicts if
  arbitrage capital is a property of the venue (W for Bitstamp's perps) and not of the coin: all 12 coins trade above
  $290k a day, the range where the Kraken table below says rents are near zero on a liquid venue.
- **A second, larger cross-section: the lab's own Kraken volume buckets** (post hoc, `xfund_eea_v1/FINDINGS.md:66-71`).
  Return of the Kraken+Hyperliquid book (% of book a year at 1x) by the coin's Kraken volume:

  | Kraken volume a day | Coins in universe | Coins traded | % of book | per universe coin |
  |---|---|---|---|---|
  | under $10k | 16 | 14 | +11.21 | +0.70 |
  | $10k-100k | 31 | 28 | +12.42 | +0.40 |
  | $100k-1M | 40 | 13 | +0.66 | +0.016 |
  | over $1M | 24 | 1 | -0.02 | -0.001 |

  This is the kink: the rent is positive where theta exceeds W/m and about zero where capital is slack. It is a hinge at
  about $100k a day, not a power law, which is why the 12 Bitstamp coins, all above the hinge, show only a faint slope.
  The buckets were not pre-registered, four points cannot carry a test, and the rule picks coins by trailing funding.

## 5. Capacity of a small account

**Formula.** The cost of trading Q on the thin leg is `n Y sigma sqrt(Q/ADV)` (Toth et al. eq. 1; n = number of
impacted trades, 2 for entry and exit). Net rent per trade is `R_H - c_fee`, where R_H is the rent collected over the
holding period H and c_fee the explicit round-trip fees, both as fractions of the stake. Break-even:

`Q* = ADV ((R_H - c_fee)/(n Y sigma))^2`.

- Profit is `Q a - b Q^{3/2}`, with a = R_H - c_fee and b = n Y sigma/sqrt(ADV). It peaks at Q_opt = (4/9) Q*, where it is
  `Q_opt a/3`. A stake above (4/9) Q* is already giving back profit.
- The law is for metaorders below ADV. I cap Q* at 10% of ADV. Q* scales as ADV, 1/sigma^2, 1/Y^2 and (net rent)^2.
- The brief's version has n = 1 and no cap. Mine has n = 2 for a round trip and the cap.

**Calibrating Y on the lab's own books.** The lab measured Kraken book walks at $500, $1,000, $2,500
(`xfund_eea_v1/FINDINGS.md:77-82`, one snapshot, shown books not fills). I subtract half the quoted spread and divide
by sigma sqrt(Q/ADV), taking sigma = 5% a day (assumed) and ADV at the bucket's geometric centre (assumed):

| Kraken volume | Y at $500 / $1k / $2.5k | Exponent, $500 to $2,500 |
|---|---|---|
| under $10k | 0.012 / 0.022 / 0.039 | 1.23 |
| $10k-100k | 0.043 / 0.042 / 0.063 | 0.74 |
| $100k-1M | 0.044 / 0.042 / 0.039 | 0.43 |
| over $1M | 0.139 / 0.153 / 0.118 | 0.40 |

- In the two liquid buckets the exponent is 0.40-0.43, inside Toth's 0.4-0.7, and Y is stable across sizes. The two
  thin buckets are in the linear regime where the book runs out (exponent 0.74-1.23). Bucci's crossover says
  the same.
- Y is **0.04-0.15, not 1**. A book walk at tiny size is a temporary cost, not the metaorder's end-of-order impact.
  **Capacity is the most uncertain number on this page, because it moves with 1/Y^2.** I show both Y = 1 (the user's) and
  Y = 0.06 (the lab's median of the liquid buckets). The cheap fix is to log walks at three sizes in R549's forward lane.

**Bitstamp-Hyperliquid, per coin** (hold 14 days, rent = the rule's gross funding earned a year x 14/365, fees =
round trip, both legs, at 2x R550's unit = 26 bp, n = 2, cap 10% of ADV; ADV and sigma from `coin_days.csv`):

| Coin | ADV $ | sigma | Q* with Y = 1 | Q* with Y = 0.06 |
|---|---|---|---|---|
| AVAX | 292k | 3.7% | 39 | 10,730 |
| LINK | 296k | 3.3% | 370 | 29,608 |
| ADA | 384k | 3.7% | 56 | 15,615 |
| ASTER | 441k | 3.1% | 206 | 44,123 |
| TAO | 763k | 4.4% | 5,751 | 76,289 |
| SUI | 785k | 4.3% | 5 | 1,452 |
| DOGE | 1.30M | 3.4% | 209 | 58,026 |
| HYPE | 1.75M | 4.2% | 4,241 | 174,662 |
| XRP | 2.20M | 3.3% | 0 | 0 |
| SOL | 3.43M | 3.2% | 5,212 | 343,349 |
| ETH | 5.12M | 3.1% | 1,096 | 304,355 |
| BTC | 7.40M | 2.3% | 0 | 0 |

For the owner, a leg is S x 1.5/2 split over 10 slots: EUR 2k, 5k, 10k give about $150, $375, $750 per slot (before FX).
At Y = 1 the stake exceeds Q* on AVAX, ADA and SUI at EUR 2k, and also on LINK, ASTER and DOGE at EUR 10k; at Y = 0.06
the smallest Q* with a positive net rent is SUI's $1,452, so none binds. BTC and XRP have no net rent after 2x fees at
a 14-day hold. **Kraken thin coins**: with a 100%/yr gap, 14-day hold, 3x
fees and 5% volatility, Q* is capped by 10% of ADV: about $500, $3,000, $30,000 for ADV $5k, $30k, $300k (with Y = 1
and a 50% gap, $91, $545, $5,450). Twenty slots therefore hold tens of thousands of dollars, the same order as the lab's
own capacity figure of $40-100k (`docs/strategies/STRATEGY_BOOK.md`, card A1).
At EUR 2k to 10k every row is capital-bound, not depth-bound, if Y is near 0.06.

## 6. The rent map

**Definitions and bars.**
- R0: the latest level, annual % of one-leg notional at "real" cost = 1x level minus the 1x-to-3x drag in R535's table
  (Kraken sleeve 3.7 points, Kraken+HL 4.0, Deribit 3.4, Bitfinex 1.0). "Now" is 2026-09-01 to 11-16 (77 days);
  "6m" is 2026-06-01 to 11-16. A 30-day read has an SE of about 9.5 points (`reading_chain_20261203.md` §8), so 77
  days is about 6 points.
- Bar: 5.55% (the December page's break-even at 1x real cost, 1.5x leverage; range 3.8-7.9). It is about the bill
  (4.13%) on two-leg capital at 1.5x: 2 x 4.13/1.5 = 5.5.
- Path: R(t) = R0 e^{-lambda t}. R_inf = 0 is an assumption, supported only by Bitfinex and Deribit reaching it.
- lambda scenarios: slow 0.23 (the pooled estimate minus two SE), central 0.38, fast 0.90 (a guess, motivated by the
  out-of-sample over-prediction in section 3.3; not fitted). Half-lives 3.0, 1.8, 0.8 years.
- PV per unit notional: R0 (1 - e^{-(lam+r)T})/(lam+r) - bar (1 - e^{-rT})/r with T = ln(R0/bar)/lam, r = 4%.
  EUR at stake S uses one-leg notional S x 1.5/2. Income is above the bar, so EUR 0 means "no better than the bill".

| Payer | theta proxy | W/m proxy | R0 now / 6m | Half-life, central (slow-fast) | Excess income now, EUR a year at 2k / 5k / 10k | PV central at 2k / 5k / 10k (now) | PV, 6m level, at 10k | Gone: central (slow, fast) |
|---|---|---|---|---|---|---|---|---|
| Kraken sleeve, 4 pairs | top-20 \|gap\| 47-59%/yr in Q4 2026, from 170 in Q1 (`reflection_20261125_decay.md` §4) | coins under $100k a day on Kraken carry 97% of return; isolated margin per venue | 12.1 / 22.5 | 1.8 y (3.0-0.8) | 98 / 245 / 490 | 85 / 213 / 427 | 1,731 | 2028-12 (2030-04, 2027-10) |
| Kraken+HL (A1) | same, one pair | same | 7.9 / 11.4 | 1.8 y | 34 / 86 / 172 | 15 / 37 / 73 | 354 | 2027-11 (2028-06, 2027-04) |
| Bitstamp-HL, 2x (3x: -2.3 / 5.9) | HL floor 10.95% plus dispersion; gross funding 10.9%/yr | Bitstamp median $1.26M a day per coin; 10th percentile $109k; margin per venue | 0.2 / 7.9 | 1.8 y | negative now; at the 6m level 36 / 90 / 179 | 0 / 0 / 0 now; 16 / 39 / 78 at 6m | 78 | 2027-11 (2028-06, 2027-04) at the 6m level; already at the 61-day level |
| Deribit sleeve, 4 pairs | HL floor 10.95% minus Deribit dead zone (+-0.025% per 8 h) | liquid coins, USDC perps, portfolio margin | 1.0 / 0.5 | 1.8 y | negative | 0 | 0 | already below the bar |
| Bitfinex sleeve, 4 pairs | dead zone +-5 bp | liquid | -10.3 / -10.0 | inverted | negative | 0 | 0 | inverted; no decay model applies |
| Weekend fade, xyz and Lighter, 3x, unhedged | 43 events a weekend with \|W\| >= 50 bp (B), 31 (A) | $5k a trade; $10k round trip 19 bp against 7 bp on weekdays; 58 of 72 markets isolated-only | 15.9 bp an event net at 3x (A 22.1) | unidentified: 1.8 y prior, 0.2 y if like R468 | 83 / 207 / 413 bill; income 496 / 1,240 / 2,480 | 663 / 1,658 / 3,316 (lam 0.38); 288 / 721 / 1,442 (0.9); 88 / 220 / 439 (3.0) | 3,316 | 2031-08 (2028-12 at 0.9; 2027-07 at 3.0) |
| Asia close (R468) | night moves of home exchange | thin | B: +4.4 / -0.8 / -5.9 bp at 1x / 2x / 3x | n/a | negative | 0 | 0 | gone in sample B |

**Weekend fade arithmetic** (`xyzwknd_v1/FINDINGS.md:30`, `mechanism_map.md` closed-market row): cost at 3x is
42.4 - 22.1 = 20.3 bp, so sample B nets 36.2 - 20.3 = 15.9 bp. Annual income = min(S L, 43 x $5k) x 15.9 bp x 52 with
L = 3: $2,480 at EUR 10k. The market's own cap is $216k of notional, so the owner is capital-bound until about EUR 70k.
Bill on capital: EUR 413. P is 0.36 (R530's forecast, `registry/rounds.csv` note; the same table gives R509
0.45).

**Why rank 1 should not be believed yet.**
- Sample B is six weekends, three of them positive (-5, +31, -62, +64, -69, +219 bp).
- The trade is unhedged. Event SD is 140 bp against a mean of 16 bp net; 30 trades a weekend leave a weekly SD above the weekly mean.
- It uses 3x. At 1.5x, income falls to EUR 1,240 and the PV at EUR 10k to 948 (341 weighted at lambda 0.38), still above
  the Kraken sleeve's 192. At lambda 3.0 (R468's pattern) it is 158 weighted at 3x and 45 at 1.5x, below the sleeve.
- R530's balanced variant (long and short in equal notional, `registry/rounds.csv`) is hedged against the weekend's market
  move. Its forward read (from 2026-12-04) decides.

**What the carry rows depend on.**
- Kraken's R0 is a 77-day level with a 6-point SE, taken from the period when the whole family dropped. The 6-month
  level is 22.5, and PV at EUR 10k is 1,731 against 427 at the 77-day level. The ranking between rows 2 and 3 does not
  depend on this, and the size of both does.
- A venue failure is not in the PV. The lab puts it at about 2% a year of the stake (`bitstamp_px_v1/FINDINGS.md`), which
  alone removes 2 of the 12.1 points.
- Rows 2 and 3 overlap: A1 is one of the four Kraken pairs.

**Where the next payer is (the theory's rule).** A rent persists where all of these hold:
1. theta rises faster than W/m can follow (new demand: 24/7 equity perps after HIP-3's $3.1B open interest, new EEA
   venues);
2. the capital barrier is legal or operational, so k0 is small (KYC and licensing, a margin account on each venue);
3. m is high because positions cannot be netted (isolated margin, two venues);
4. the thin end of the cross-section (coins and names under $100k a day).
The lab's census (`reflection_20261125_census.md`) says the floor-versus-floorless class has fixed membership. The
theory then predicts the next rent is a *new venue pair* (Bitstamp was one) or a *new asset class on a venue where
isolated margin binds* (the weekend fade), and that each will decay at lambda about 0.4 once a second pool of capital
arrives. Check: rank the lab's candidate lists by (theta - W/m) rather than by the size of the gap seen so far.

## 7. Three new candidate payers, each with a prediction that would confirm or kill the theory

Grep done: `registry/methods.csv` and `docs/` contain no match for margin-funding book, FRR, funding offers, stock
lending as a lender (the only hit is ORTEX data, "not bought"), Bitvavo or Bitpanda. (Close neighbours: M248 put-call parity BLOCKED,
M491 ETP premium, M494 index reconstitution, M535 USDe flow, M098 prediction markets not legal for the owner, PAXG carry
in `docs/LEADS.md`. I excluded them.) All rent sizes below are guesses; none is calibrated.

**C1. The lender side of Bitfinex's peer-to-peer margin-funding book (fUSD, fUST).**
- Mechanism: this is HMRW's market with the book visible. Margin traders pay a rate for leverage (theta); lenders are
  W; there is no m for the lender except counterparty risk. The rate is the price of leverage, and it should rise with
  past BTC returns (HMRW's regime term) and fall as offered funding grows.
- Data: Bitfinex public funding statistics, `https://api-pub.bitfinex.com/v2/funding/stats/fUSD/hist` (I fetched sample
  rows from 2021 and from the present; 12 columns including rate, average period, funding amount, amount used). Units
  of the rate column are **not verified** (values near 1e-6 look wrong), so I did not use them.
- Prediction (kinked model, binding when used/offered is near 1): over at least 24 months of monthly data, the
  change in the lender rate regresses on the change in log offered funding with a negative coefficient (|t| >= 2.5),
  and on BTC's past-120-day return with a positive one (t >= 2). In months with utilization >= 0.98 the rate exceeds its
  median.
- **Kills the theory** (the mechanism in its most literal market) if the offered-funding coefficient is >= 0 with the
  past return as instrument, or if the rate's rank correlation with utilization is below 0.1 over 24 months.
- **Kills the payer** if the median lender rate minus the cash rate over the last 12 months is below 0.5 points a year, or below the
  6% bar (4.13% bill plus about 2% venue-failure cost).
- Theory-implied: lambda about 0.38 (prior); capacity: the owner's EUR 10k is invisible against the book, so capital-bound.

**C2. The lender side of equity borrow (hard-to-borrow shares).**
- Mechanism: demand theta is short sellers; W/m is lendable supply, slow because lenders are custodians. Duffie 2010
  (p.6-7) uses exactly this, with Duffie-Garleanu-Pedersen 2002: lending fees are a rent that decays as supply of
  lenders arrives. The owner can hold the shares and lend them if the broker offers a lending programme (**access
  from France not verified**).
- Data: a public borrow-availability feed from a broker (not checked; I know the format only from memory), plus
  free float. Not held.
- Prediction: across names with fee above 5% a year, log(fee) falls in log(available shares/float) with a kink at low
  availability (flat near the minimum fee above about 5% availability, steep below). Median half-life of a fee episode
  after a spike is 20 to 60 trading days.
- **Kills the theory** here if the median half-life is above 120 trading days or the slope above the kink is >= -0.1.
  **Kills the payer** if the lender's share of the fee, after the broker's cut and the 31.4% flat tax, is under the bill.

**C3. The cross-venue spot premium on small tokens between EEA exchanges (Kraken, Bitstamp, Bitvavo, Bitpanda, Coinbase).**
- Mechanism: the barrier is a KYC account and a SEPA transfer per venue, so k0 is small and m is 100% (pre-funded
  inventory on both sides). The thin end of the cross-section should hold the rent.
- Data: public tickers and books on EUR pairs, recorded minute by minute for about a month (not held).
- Prediction: for tokens listed on three or more of these venues, the median absolute mid gap net of two taker fees
  is at least 3x larger in the bottom tercile of ADV than in the top tercile; the elasticity of the gap in ADV lies in
  (-1, -0.3); the half-life of a gap episode is under one hour in the top tercile and over twelve hours in the bottom one.
- **Kills the theory** if the elasticity is above -0.1 (capital is not what limits the closing) or the bottom-tercile
  half-life is under two hours (capital is fast here). **Kills the payer** if the median net gap at a $1k size is under
  10 bp, since two crossings at Kraken's 15-20 bp per side swallow it.

**What each says about the theory as a whole.** C1 tests the kink and the regime term where the model is nearly
literal. C2 tests the decay law in a market with a decade of history. C3 tests the claim that the barrier is capital speed,
not trading cost. If C1 and C2 fail, the HMRW model describes funding on perps and not rents in general. If only
C3 fails, the barrier in this lab's payers is cost, not capital.

## 8. What is theory, what is calibration, what is a guess

| Item | Status |
|---|---|
| Kinked clearing R(theta, W/m), eq. 73-76 | Theory (HMRW App. G), not tested here beyond the sign of the cross-section |
| Entry rule dW/dt = (k0 + k1 W)(R - h)+ | My construction from GV 2002/2018 (k1 W) and SV 1997 (k0). Not tested |
| Logistic law, c, rho, half-life ln(2 + c)/rho | Derived; checked against numerical ODE (20 tests). Not tested in data |
| lambda = 0.375 (31% a year) | Calibration on seen data, 498 pair-months, 12 pairs but 3 sleeves. The exponential is a convenience |
| "Fast" lambda 0.90 | Guess, motivated by the out-of-sample over-prediction |
| R_inf = 0 | Assumption |
| Bar 5.55% | The lab's number from the December page (assumed inputs, range 3.8-7.9) |
| Kraken sleeve R0 = 12.1 | Seen 77-day level minus the lab's cost drag; SE about 6 |
| Cross-coin slope -0.13 | Calibration on seen data; 12 coins; p 0.07-0.14 |
| Y = 0.06 | Calibration from one snapshot of shown books, sigma and ADV assumed |
| Y = 1 | Toth et al.'s "order unity", for metaorders in equities and futures |
| Weekend family lambda | Not identified |
| P weights (0.36, 0.45) | The lab's own forecasts |
| C1-C3 sizes and thresholds | Guesses; the structure of each prediction is the theory's |
| Hyperliquid's floor, Kraken's premium-only rule | Facts from the lab's venue-rule reading (`mechanism_map.md`) |
| Kyle's lambda | Secondary source, unchecked |

**What the lab's data cannot give.** k0, k1, m and eta separately; the branch (slack or binding) a pair is on; any
forward statement. It cannot tell a decay of W from a decay of theta. The January 2026 to November 2026 series have one
bear market and one rally, and the regime term is estimated from 2021-2026 with the family's own decay in it.

## 9. Reproduction notes
- Panels and regime: `experiments/gap_breadth_ext_v1/results/pair_daily_net_1x.csv`; BTC daily from
  `https://www.bitstamp.net/api/v2/ohlc/btcusd/` (step 86400); month definitions as in `scripts/check_gap_trend.py`.
- Pooled fit: scipy `least_squares`, parameters L_p (12), lambda_s (3), g (3), bounds lambda in [0, 1.5]
  (exponential) or [0, 1] (linear); month-cluster bootstrap 300 draws, seed 7.
- Pair level: regime term fixed at the pooled g, L_p and lambda_p per pair, bounds [-1, 3]; 200 draws, seed 11;
  DerSimonian-Laird across pairs (floor of 0.05 on the SE).
- Cross-coin: `bitstamp_px_v1/results/coin_days.csv` for ADV (median `bitstamp_notional_usd`), sigma (SD of `r_B`) and |G|;
  per-coin 2x nets copied from `bitstamp_px_v1/FINDINGS.md`.
- Quotes under 25 words were matched against the extracted PDF text by a script; all 20 matched on the page given.
  Kyle's quote was not checked.
- Open follow-ups that need an owner decision or data: log Bitstamp and Kraken book walks at three sizes (pins Y);
  fetch Bitfinex's funding history with unit checks (C1); a numeric effect column in the registry (per-family decay).
