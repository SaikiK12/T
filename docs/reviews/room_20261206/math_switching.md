# Axis A: the mathematics of trading the Bitstamp-Hyperliquid funding gap with a proportional cost (2026-12-06)

**POST HOC / EXPLORATORY, on seen data.** Nothing here is frozen, registered or a verdict on R549/R550. Every number in
sections 4 and 5 was computed on the window the lab has already looked at (2025-12-05 .. 2026-11-30), after the frozen
results were known. Data from 2026-12-01 onward was not read: the loader streamed the pinned CSVs and discarded every
row stamped after 2026-11-30 00:30 UTC while reading.

Code: `lab/switching.py` (pure functions, no data access) and `tests/test_switching.py` (29 tests, all pass).
The backtest scripts lived in a scratch directory that was deleted at the end, as required, so section 4 is reproducible
from its written specification and the library functions, not from a saved script.

Sign convention. The frozen runner defines `G_d = H_d - B_d` (Hyperliquid minus Bitstamp,
`experiments/bitstamp_gap_v1/PREREG.md`, "Features, formulas and rules"). The request wrote the reverse. I use the
frozen one. Nothing below depends on the sign because the policies are symmetric in `x -> -x` when `mu = 0`.

## 0. Result in six lines

1. **Nothing survives.** Across 126 candidate strategy configurations (ledger, section 5) the best walk-forward gain over
   the frozen rule is **+1.41 %/yr** (Kalman-filtered band, `mu = 0`, 3x cost, 271 out-of-sample days, NW t(lag 20) 2.93).
   One-sided Bonferroni p over 126 trials is **0.21**; every deflated Sharpe ratio is 0.00.
2. **At the decision cost (2x) the best gain is +0.79 %/yr (t 1.4)**, and at 1x it is +0.10 (t 0.2). The gains appear only
   at 3x, and they come from lower turnover, not from better gross carry (gross is 0.4 to 2.9 points worse).
3. **The theory band is about twice the frozen threshold.** Median model-optimal entry threshold across the 13 coins:
   **10.3 %/yr at 1x, 16.2 at 2x, 21.1 at 3x**, against R549's 5 %/yr. The frozen 5 % equals the noise-free one-way
   break-even (median 4.9 %/yr at 1x). Using the theory threshold on the frozen 14-day-mean signal makes it worse
   (-0.9, -1.9, -2.9 %/yr at 1x/2x/3x).
4. **In-sample gain is mostly lost out of sample.** The same band with parameters fitted on the whole window gains
   +2.20 %/yr at 3x (t 4.3, in-sample); walk-forward keeps +0.77 (35 %). The Kalman band keeps 87 % at 3x (1.41 of 1.62),
   still not significant after deflation.
5. **A per-coin gap mean estimated on past data hurts** (all 24 paired differences negative, -1.0 to -13.7 %/yr). The coin means do not persist: correlation of
   first-half and second-half means across 13 coins is 0.05, and the sign agrees for 5 of 13. This is the regime-change
   failure of the model, measured.
6. **Inverse-variance slot weights lose 1.5 to 2.7 %/yr** (t -1.4 to -3.6). The highest-variance coins (TAO, HYPE, SOL) are
   among the best payers in R549's per-coin table, which is consistent with the loss but not tested separately.

No PREREG outline is written: the only configuration near significance is at a stress cost level, it fails deflation, and
its gain is a turnover saving that the frozen rule's own filter already captures at 1x. Section 6 gives the arithmetic.

## 1. What was read

- **Frozen lane.** `experiments/bitstamp_gap_v1/PREREG.md` and `FINDINGS.md` (R549: funding only, 2x net +8.35 %,
  NW t 7.26 at lag 10 and 5.72 at lag 20), `experiments/bitstamp_px_v1/FINDINGS.md` (R550: with price legs +8.64 %, top-10-day
  share 0.521), `scripts/run_bitstamp_gap.py` (rule, cost, turnover and weight code), and
  `docs/reviews/room_20261204/reading_books.md` (its test T3 is the inverse-variance weighting tried here as variant c;
  its Gromb-Vayanos eq. 11 point, that a gap can persist because the hedge has residual risk, is why a persistent mean
  is not exotic).
- **Replication of the frozen engine.** My engine reproduces R549's portfolio net to 1e-16 at the three cost levels:
  9.953 %, 8.348 %, 6.743 % per year at 1x, 2x, 3x; NW t at lag 20 of 7.15, 5.72, 4.38; turnover 24.7 units of
  one-leg notional per year. It uses `scripts/run_bitstamp_gap.py` itself for aggregation, signal, turnover and
  cost (`aggregate`, `signal_from`, `turnover`, `cost_unit`).
- **Literature, what was legally readable** (text extracted from the PDFs; page = PDF page, printed page in brackets
  where it differs):

| Source | Copy used | What I read |
|---|---|---|
| Leung & Li, "Optimal mean reversion trading with transaction costs and stop-loss exit", IJTAF 2015 | arXiv 1411.5062v2 | abstract, §2.2, model (2.1) p. 3, F and G (3.3)-(3.4) p. 6, Thm 4.2 p. 9, Prop 4.3 p. 11, Thm 4.5 p. 12, Prop 4.6 and Remark 4.7 p. 13. Not read: §5 (stop-loss) and the proofs |
| Bertram, "Analytic solutions for optimal statistical arbitrage trading", Physica A 389 (2010) | SSRN 1505073 preprint (13 Nov 2009), via a mirror | abstract and §3.1 (maximum expected return, eq. 13, p. 9). Not read: the first-passage derivations and the Sharpe-ratio section |
| Garleanu & Pedersen, "Dynamic trading with predictable returns and transaction costs", JF 68(6) 2013 | JF accepted manuscript (CBS repository) and the March 2012 working paper | Props 1-4: JF PDF pp. 12-14 (printed 10-12); WP pp. 9-12 |
| Almgren & Chriss, "Optimal execution of portfolio transactions", J. Risk 2000 | squarespace-hosted PDF | PDF pp. 1, 11 only (cost model); not the optimal-trajectory sections |
| Zhang & Zhang, "Trading a mean-reverting asset: buy low and sell high", Automatica 2008 | **not read.** The only copy found (academia.edu) returned 403 | cited through Song, Yin & Zhang, ACC 2008, p. 1029 (PDF p. 1) |
| Elliott, van der Hoek & Malcolm, "Pairs trading", Quant. Finance 5(3) 2005 | **not read**, abstract only | state-space model of a spread observed in noise |
| Bailey & Lopez de Prado, "The deflated Sharpe ratio" (2014) | author PDF | eq. (1), p. 7; the repo's `lab.inference.dsr` implements it |

Quotes (each under 25 words): Leung-Li p. 11, "the optimal liquidation level b* is increasing in c"; Leung-Li p. 13,
"The optimal entry level d* ... is strictly decreasing in the transaction cost"; Bertram p. 9, "the optimal entry and exit
bands must be symmetric about zero"; Garleanu-Pedersen WP abstract, "trade partially towards the current aim"; Song et al.
p. 1029, "the optimal stopping times can be determined by two threshold levels" (their description of Zhang & Zhang);
Almgren-Chriss p. 11, "The linear model (7) is often called a quadratic cost model".

**A discrepancy in the literature.** The March 2012 working paper prints the trading-rate quadratic (eq. 9, p. 10) with
`gamma + lambda rho` and `4 gamma lambda (1 - rho)`. The JF manuscript (p. 12, eq. 9) prints
`gamma (1 - rho) + lambda rho` and `4 gamma lambda (1 - rho)^2`. I derived the Bellman fixed point myself (section 2.4);
it matches the JF form, and `tests/test_switching.py::test_closed_form_is_the_fixed_point_of_the_bellman_recursion`
checks it against an iterated Riccati recursion. Use the JF form.

## 2. Mathematics

### 2.1 Model and the quantity that is traded

Let `G_t` be the daily gap (a rate per day) and `x_t` in `[-1, 1]` the position held over day `t+1`, chosen after day `t`
is observed. R549 earns `x * G` with no price leg, so the position pays `x_t G_{t+1}` and costs `c |x_t - x_{t-1}|`, where
`c` is 6.5 bp per unit at 1x (2 bp Bitstamp + 4.5 bp Hyperliquid, entry or exit; a flip costs `2c`).

**Gap model.** `G_{t+1} - mu = phi (G_t - mu) + sigma eps_{t+1}`, `eps ~ N(0,1)` (an OU process sampled daily:
`phi = exp(-kappa dt)`, half-life `ln 0.5 / ln phi`). The forecast is `alpha_t := E_t[G_{t+1}] = mu + phi (G_t - mu)`, and
`alpha` is again AR(1):

    alpha_{t+1} - mu = phi (alpha_t - mu) + phi sigma eps_{t+1}.

Expected reward per day is `x_t alpha_t - c |x_t - x_{t-1}|`; the noise `x_t sigma eps_{t+1}` has mean zero, so a
risk-neutral trader sees only `alpha`. R549's own timing agrees: `S_d` uses `G` up to `d-1` and earns `G_d`.

**Hidden persistent mean in noisy gaps (Kalman).** Let `G_t = mu + m_t + e_t`, `m_t = rho m_{t-1} + eta_t`,
`eta ~ N(0, s_eta^2)`, `e ~ N(0, s_e^2)`. The filter gives `m_{t|t} = rho m_{t-1|t-1} + K v_t`, with innovation
`v_t ~ N(0, F)`, `F = P^- + s_e^2`, `K = P^- / F`, and `P^-` the steady-state prior variance (`lab.switching.alpha_innov_sd`).
Then `alpha_t = mu + rho m_{t|t}` obeys

    alpha_{t+1} - mu = rho (alpha_t - mu) + rho K sqrt(F) * N(0,1).

So the same dynamic programme applies with `(phi, phi sigma)` replaced by `(rho, rho K sqrt F)`. With `s_e = 0` it
collapses to the AR(1) case (`K = 1`). Two facts follow.

1. **OLS on noisy gaps is biased toward zero.** The slope of `G_{t+1}` on `G_t` is `rho (1 - s_e^2 / Var G)`, i.e.
   `rho` times one minus the noise share. XRP: Kalman `rho` 0.95, noise share 0.38, product 0.59; OLS `phi` 0.62. The half-life
   read from OLS is 1.5 days, from the filter 13.6 days. XRP, ASTER and DOGE gain 12.8, 13.8 and 7.8 log-likelihood
   units from the noise term; the other ten gain 4.0 or less (in-sample, one extra parameter, mean fixed at the sample mean).
2. **A smoother signal is not a better forecast of a different thing.** It is the same object, `alpha`, estimated with less
   noise. That is what R549's 14-day mean approximates.

(Elliott, van der Hoek & Malcolm 2005 use this state-space form for a price spread; I read only their abstract.)

### 2.2 The optimal policy under a proportional cost

Maximise `E sum_t beta^t [ x_t alpha_t - c |x_t - x_{t-1}| ]`, `|x_t| <= 1`, with `beta = 1 - r - h`. The discount `r` is
the opportunity cost (4.13 %/yr bill, the repo's hurdle) and `h` is a per-day hazard that the model itself stops being true.
Bellman equation:

    V(x_-, alpha) = max_x { x alpha - c |x - x_-| + beta E[ V(x, alpha') | alpha ] }.

**Structure (proved).** The maximand is jointly concave in `(x, x_-)`, so `V` is concave in `x_-`. The reward is linear in `x`
and the cost is piecewise linear, so the optimum is a no-trade region around the current position: trade only when the
marginal value of a unit exceeds `c`. 
**Thresholds (exact characterisation).** Let `D(alpha) = alpha + beta E[ V(1, alpha') - V(0, alpha') | alpha ]`, the value of
holding one more unit. From flat the trader buys iff `D(alpha) >= c`; from long the trader keeps the position iff
`D(alpha) >= -c`. Hence the entry threshold `a_in` solves `D(a_in) = c` and the exit threshold `a_out` solves
`D(a_out) = -c`. In the numerical solution `D` is increasing in `alpha` (the gain from holding rises with the forecast; I did not prove it), so `a_out < a_in`: **hysteresis**. This is the same structure as Leung-Li's
optimality conditions (their eq. 4.3, `F(b) = (b - c) F'(b)` for the exit, and eq. 4.11 for the entry), with a different payoff.

**Closed forms that exist.**

- *Zero cost.* `D` has no `c` to beat, so `x_t = sign(alpha_t)`: trade always. Both thresholds are 0
  (test `test_zero_cost_trades_always_on_the_sign_of_alpha`).
- *Very large cost.* `c > sup D`: never enter, thresholds are `+-inf` (test `test_large_cost_never_trades`).
- *Noise-free limit, `mu = 0`, `sigma -> 0`.* Then `alpha_{t+k} = phi^k alpha_t` never changes sign. Entering at
  `alpha_0 > 0` and holding for ever earns `alpha_0 / (1 - beta phi)`, so the entry rule is

      alpha_0 >= theta_det = c (1 - beta phi)         (one way, never unwound)
      alpha_0 >= 2 c (1 - beta phi)                   (if the exit is also paid, e.g. a forced end date)

  The numerical programme returns 1.043 against 1.041 at `sd_innov = 0.1` bp (`phi = 0.84`, `c = 6.5` bp, bill-only `beta`;
  test `test_threshold_is_at_least_the_noise_free_value_and_approaches_it`).
- *Monotonicity.* The entry threshold rises with `c` and with the noise `sigma` (tests for both). Leung-Li prove the
  exit level increases and the entry level decreases in `c` for their price problem (Props 4.3, 4.6).
- *Dependence on `c`.* From the numerical solution (`phi = 0.84`, `sigma_alpha = 1.7` bp) the local log-log slope of
  `a_in` in `c` falls from 0.96 (`c` between 0.05 and 0.2 bp) to 0.57 (`c` between 3.2 and 12.8 bp). I do not claim a power law.
  A small-noise expansion is not derived here.

**Numerical solution used.** `solve_band(mu, rho, sd_innov, cost, beta)` discretises `alpha` on 241 points over `+-5`
stationary standard deviations, builds the Gaussian transition by CDF binning, and runs policy iteration on
`3 x 241` states (positions -1, 0, +1). Position set check: replacing it by `{-1, -0.5, 0, 0.5, 1}` changes the value
function by exactly 0 (scratch check at `mu = 0, 1`, `c = 6.5, 13`), so half positions are ties, not improvements.

**What the solution looks like (`mu = 0`).** `phi = 0.84`, `c = 6.5` bp, `sd_innov = 1.7` bp: enter long at
`alpha >= +2.37`, enter short at `<= -2.37`; once long, hold until `alpha < -2.37`, then go **directly** to short. Flat is visited only
at the start. The exit-to-flat threshold coincides with the flip threshold, so the rule is a Schmitt trigger on the sign of
`alpha` with half-width `theta(c, phi, sigma)`. Bertram's symmetry result (§3.1: bands symmetric about the mean) points the same way
for his price problem. For `mu != 0` the band shifts and becomes asymmetric (`mu = 1` bp/day, same other numbers: enter long at
+1.93, exit long at -2.84).

**Mapping to Leung-Li and Bertram, and where they differ.** Leung-Li's position earns `X_tau - X_nu` for an OU price
`dX = mu_LL (theta_LL - X) dt + sigma dB` (their notation, p. 3). With `r -> 0`, `X_tau - X_nu` equals
`E int mu_LL (theta_LL - X_s) ds` plus a martingale. So their long position earns the rate `alpha = mu_LL (theta_LL - X)`, an OU
process with the same speed, which is the structure used here. Three differences matter: (i) they solve **one**
enter-then-exit cycle with discounting applied to price levels, so thresholds depend on `r` through
`F(x) = int_0^inf u^{r/mu_LL - 1} exp( sqrt(2 mu_LL / sigma^2) (x - theta_LL) u - u^2 / 2 ) du` (their eq. 3.3); with `r -> 0` the
exit level grows without bound (their Remark 4.7, p. 13, gives `b* = c + sigma / sqrt(2r)` for `mu = 0`), which a repeated problem does not do; (ii) Bertram maximises long-run return per unit time over repeated
cycles with no discounting and obtains `a* = -m*` and eq. (13), still for a price that is traded, not a carry that accrues;
(iii) neither has the position cap or the flip. For a carry trade the payoff functional is `int alpha dt`, so the repeated discounted
programme above is the right object. Leung-Li and Bertram supply the structure (two thresholds, symmetric, ordered by cost), not the numbers.
Zhang & Zhang (via Song et al. p. 1029) reach the same two-threshold form with slippage cost.

### 2.3 Estimation of the inputs

`fit_ar1` is OLS on consecutive observed pairs (intercept, slope, residual sd with ddof 2). `fit_ar1_noise` maximises the
Kalman likelihood over `(rho, s_eta, s_e)` with `mu` fixed, L-BFGS-B from three starts. `phi` is clipped to `[0.05, 0.98]`
before use. `mu` is either 0 or an empirical-Bayes shrunk coin mean (sample mean shrunk toward the pooled mean with weight
`tau^2 / (tau^2 + SE^2)`, `SE^2 = Var(G)(1 + phi)/(1 - phi)/n`).

### 2.4 Garleanu-Pedersen: trade partially toward an aim

**Setting (JF manuscript, Prop. 1-3).** Maximise `E sum (1-rho)^{t+1} (x r - (gamma/2) Sigma x^2) - (1-rho)^t (lambda/2) Sigma dx^2`:
quadratic cost proportional to variance (their Assumption 1, `Lambda = lambda Sigma`). The value function is
`V = -A x^2 / 2 + q x f + ...`. In the scalar case, dividing by `Sigma`, the Bellman recursion for `A` is

    A = lambda (1-rho)(gamma + A) / ( lambda + (1-rho)(gamma + A) ),

whose positive root is

    a = [ -(gamma (1-rho) + lambda rho) + sqrt( (gamma (1-rho) + lambda rho)^2 + 4 gamma lambda (1-rho)^2 ) ] / ( 2 (1-rho) )      (JF eq. 9)

The optimal rule is `x_t = (1 - a/lambda) x_{t-1} + (a/lambda) aim_t`. **Trading rate `a/lambda` in `(0, 1)`:** it falls with the
cost `lambda`, rises with risk aversion `gamma`, tends to 1 as `lambda -> 0` and to 0 as `lambda -> inf` (all tested).

**Aim for an AR(1) signal.** With `z = gamma / (gamma + a)`, `aim_t = z Markowitz_t + (1-z) E_t[aim_{t+1}]` (eq. 12), so
`aim_t = sum_tau z (1-z)^tau E_t[Markowitz_{t+tau}]`. For `Markowitz_t = alpha_t / (gamma Sigma)` and `E_t alpha_{t+tau} - mu = phi^tau (alpha_t - mu)`:

    aim_t = m_bar + [ z / (1 - (1-z) phi) ] (Markowitz_t - m_bar),    m_bar = mu / (gamma Sigma).

The factor `z / (1 - (1-z) phi)` is below 1: **aim in front of the target** shrinks the signal, more for faster decay
(smaller `phi`) and higher cost (smaller `z`). I checked the factor against a direct solution of the linear-quadratic
recursion for `q` (test `test_aim_and_rate_match_a_direct_solution_of_the_linear_quadratic_problem`).

**Why it does not fit R549's cost.** Exchange fees and spread are linear in `|dx|`; GP's cost is quadratic, which is the right
form for temporary market impact (Almgren-Chriss, p. 11: "The linear model (7) is often called a quadratic cost model"). Linear costs produce a band and
all-or-nothing trades, quadratic costs produce smooth partial trades. For a EUR 2-10k account impact is nil, so the linear
form is the relevant one. To test GP anyway I calibrate its two free numbers, `k = 1/(gamma Sigma)` (position per unit of `alpha`) and the
rate, inside the GP family by simulating the **fitted model with the true linear cost** (grid of 7 `k` values times 10
rates, 8,000 simulated days, fixed seed; `lambda` follows from the rate by `gp_lambda_for_rate`). That grid search uses simulated
data only, so it does not add to the trial count of section 5. In the one case I printed before the backtest (BTC parameters from
the first 200 window days, `phi = 0.63`), the best GP policy lost at both costs (-0.009 bp/day at 1x, -0.029 at 2x) while the band
earned +0.034 and +0.037 bp/day (at 3x the band never trades there). Linear-in-signal sizing cannot earn when the cost is linear and the signal's day-to-day
variation is mostly noise.

### 2.5 When the assumptions fail

| Assumption | Failure | What I found |
|---|---|---|
| `mu` constant | regime change in the persistent mean | First-half and second-half coin means correlate 0.05 (13 coins), signs agree for 5 of 13 (e.g. TAO +18.4 then -24.4 %/yr, HYPE +36.7 then -0.8). `mu`-hat variants lose 1.0 to 13.7 %/yr against the frozen rule. The hazard `h` in `beta` only discounts the future, it does not re-estimate `mu` |
| Gaussian innovations | jumps and spikes in `G` | `solve_band` uses a Gaussian kernel. A jump of size `J` moves `alpha` by `phi J`; thresholds set from the Gaussian `sigma` are then too tight after a spike and the policy flips on a one-day print. Any kernel can replace `_transition`; not done here |
| One venue-pair gap is an observed number | Bitstamp prints are 35 % zeros (R549 FINDINGS), a point mass the Gaussian ignores; unit and payment rule unverified | untreated |
| Cost is `c |dx|` flat | queueing, size-dependent fills, maker rebates | untreated; R549's 1x/2x/3x levels stand in for it |
| `x` earns `x G_{t+1}` only | price-leg basis, margin, venue risk | R550 found price legs add +0.97 % gross; margin and capacity unmeasured |
| Daily decisions | funding accrues at 3 and 24 prints a day | the rule trades once a day at 00:00 |
| Parameters known | they are estimated | handled by walk-forward; parameter error is why `mu`-hat fails |

## 3. Estimates per coin and the band against the 5 %/yr rule

Whole-window fits (361 days, 2025-12-05 .. 2026-11-30; in-sample, descriptive). `entry` is the model-optimal entry
threshold on `alpha` (annualised: bp/day x 3.65) at `mu = 0`, `beta = 1 - (0.0413 + 1)/365`, AR(1) dynamics, for
`c` = 6.5, 13, 19.5 bp per unit. `c*` is the one-way cost at which the model-optimal entry would equal R549's
5 %/yr.

| Coin | n | phi (OLS) | half-life d | mean %/yr | sigma_eps bp | Kalman rho / noise share | entry 1x / 2x / 3x %/yr | noise-free one-way 1x %/yr | cost c* (bp) that makes 5%/yr optimal |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 361 | 0.84 | 4.0 | -1.6 | 1.67 | 0.87 / 0.03 | 8.0 / 11.8 / 15.0 | 3.9 | 2.86 |
| ETH | 359 | 0.88 | 5.7 | +3.5 | 1.83 | 0.89 / 0.00 | 8.1 / 11.7 / 14.6 | 2.8 | 2.72 |
| SOL | 357 | 0.93 | 9.5 | -9.6 | 2.46 | 0.94 / 0.00 | 9.2 / 13.2 / 16.1 | 1.7 | 2.28 |
| XRP | 357 | 0.62 | 1.5 | +3.3 | 2.64 | 0.95 / 0.38 | 10.8 / 18.5 / 27.0 | 8.9 | 2.13 |
| DOGE | 358 | 0.78 | 2.8 | +7.8 | 1.83 | 0.96 / 0.18 | 8.6 / 13.2 / 17.5 | 5.3 | 2.65 |
| SUI | 357 | 0.85 | 4.1 | -1.1 | 2.61 | 0.86 / 0.02 | 9.7 / 14.2 / 17.9 | 3.7 | 2.20 |
| ADA | 343 | 0.75 | 2.4 | +8.0 | 2.99 | 0.89 / 0.14 | 10.5 / 16.2 / 21.1 | 5.9 | 2.05 |
| AVAX | 355 | 0.79 | 3.0 | +7.9 | 2.89 | 0.83 / 0.00 | 10.3 / 15.4 / 19.7 | 4.9 | 2.09 |
| LINK | 343 | 0.80 | 3.2 | +9.1 | 3.67 | 0.84 / 0.00 | 11.3 / 16.9 / 21.5 | 4.7 | 1.90 |
| ENA | 348 | 0.64 | 1.6 | +6.6 | 2.25 | 0.83 / 0.15 | 10.2 / 17.6 / 25.8 | 8.6 | 2.30 |
| HYPE | 268 | 0.75 | 2.4 | +12.0 | 6.47 | 0.86 / 0.12 | 14.0 / 21.8 / 28.0 | 6.1 | 1.64 |
| TAO | 241 | 0.89 | 5.7 | -13.5 | 5.81 | 0.91 / 0.02 | 13.3 / 20.1 / 25.1 | 2.8 | 1.68 |
| ASTER | 234 | 0.65 | 1.6 | +4.8 | 4.17 | 0.95 / 0.34 | 12.3 / 19.7 / 26.8 | 8.3 | 1.82 |
| **median** | | 0.79 | 3.0 | | 2.64 | | 10.3 / 16.2 / 21.1 | 4.9 | 2.13 |

- **Persistence.** OLS half-lives run 1.5 to 9.5 days (median 3.0), residual sd 1.7 to 6.5 bp/day (median 2.6). The
  Kalman noise share by coin is 0.00 to 0.38.
- **Gap mean.** Signed means run from -13.5 %/yr (TAO) to +12.0 (HYPE), median +4.8. With an AR(1) of this half-life the
  standard error of a 90-day mean is several bp/day, so most single-coin means are indistinguishable from zero in the
  window the walk-forward uses.
- **Theory band vs 5 %/yr.** The model-optimal entry is 10.3 %/yr at 1x (range 8.0 to 14.0), 16.2 at 2x (11.7 to 21.8),
  21.1 at 3x (14.6 to 28.0). The noise-free one-way break-even `c (1 - beta phi)` is 4.9 %/yr at 1x (range 1.7 to 8.9).
  R549's 5 % therefore sits on the **noise-free** break-even and at half the noisy optimum. For 5 %/yr to be the optimal
  entry the one-way cost would have to be about 2.1 bp (median; 1.6 to 2.9), a third of the 6.5 bp assumed.
- **What the band does not say.** It is a threshold on the one-day-ahead forecast `alpha`, which for AR(1) is `phi` times the last
  gap. R549's 5 % is a threshold on a 14-day mean, a smoothed level. The two are different statistics, and section 4 shows that
  transplanting the `alpha` threshold onto the smoothed level (variant d) loses money.

## 4. Walk-forward test of three alternatives

**All of this is POST HOC / EXPLORATORY.** The frozen results and the per-coin tables were known before any variant was
written.

### 4.1 Design

- **Engine.** The frozen mechanics: observed-day rule, overlap per coin, equal-slot weight `1 / max(10, sum |x|)`,
  cost on the change of the weighted position, liquidation on each coin's last overlap day, net at 1x/2x/3x. Reproduces R549.
  Positions before the evaluation start are set to 0 for **every** variant including the frozen rule, so each pays entry
  cost at the start and all are compared over the same days.
- **Walk-forward schemes (strict: parameters use only days before the refit day, expanding window).**
  - `WF30`: refit every 30 days at window days 90, 120, ..., 330; evaluated on days 90-360 (2026-03-05 .. 2026-11-30, 271 days).
    The first 90 days are a burn-in. A coin with fewer than 45 own consecutive pairs uses the cross-coin median parameters
    (HYPE, TAO, ASTER at the first refits).
  - `WFH`: one fit on the first half (days 0-180), evaluated on the second half (2026-06-04 .. 2026-11-30, 180 days). The first
    half cannot be out of sample inside the permitted window, because no earlier data was allowed in the estimation.
  - `ORACLE30`, `ORACLEH`: same days, parameters fitted on the whole window. These are **in-sample** and exist only to measure how
    much of a gain survives.
- **Variants** (each at 1x, 2x, 3x; the band and the GP calibration are re-solved at each cost):
  - `a`: Leung-Li-style band (section 2.2), thresholds from `solve_band`; `a1` forecasts `alpha` with the AR(1) fit, `a2` with the Kalman filter.
  - `b`: GP partial adjustment (section 2.4) with `(k, rate)` calibrated by simulation; `b1` AR(1), `b2` Kalman.
  - suffix `_0`: `mu = 0`; suffix `_m`: `mu` = shrunk past coin mean. `beta` carries a regime hazard of 1 per year
    (fixed before any result was seen).
  - `c`: frozen signal, slot weights proportional to `1 / Var(G_i)` from past data, normalised to mean 1 over coins with data.
  - `d`: frozen 14-day-mean sign signal, but flat inside the model-optimal entry threshold (`mu = 0`, AR(1)); no hysteresis.
  - Sensitivity: `a1_m` with hazard 0 and with hazard 1/90 per day (WF30 only).
- **Statistics.** Annualised net (mean daily x 365), Newey-West t at lag 20 for the level and for the paired daily difference
  against the frozen rule on the same days, turnover (sum of absolute changes of the weighted position, per year).

### 4.2 Results: WF30 (271 out-of-sample days)

Net annualised %, in brackets the NW t (lag 20); then the difference against the frozen rule in %/yr with its NW t; then turnover.

| Variant | 1x net % (t) | 2x net % (t) | 3x net % (t) | 1x / 2x / 3x vs frozen, %/yr (NW t20) | turnover/yr 1x / 2x / 3x |
|---|---|---|---|---|---|
| frozen R549 rule | 11.38 | 9.62 | 7.87 | 0 | 27.0 (all) |
| a1 band, AR(1) alpha, mu=0 | 10.92 (7.0) | 10.41 (5.7) | 8.64 (5.1) | -0.46 (-1.1) / +0.79 (+1.4) / +0.77 (+1.2) | 20.4 / 12.6 / 8.2 |
| a1m band, AR(1) alpha, mu-hat | 9.11 (6.6) | 6.89 (4.9) | 6.06 (4.3) | -2.27 (-3.5) / -2.74 (-2.2) / -1.81 (-1.1) | 17.4 / 9.3 / 7.0 |
| a2 band, Kalman alpha, mu=0 | 11.28 (7.1) | 9.85 (6.5) | 9.28 (5.5) | -0.10 (-0.3) / +0.23 (+0.6) / +1.41 (+2.9) | 22.7 / 14.2 / 12.4 |
| a2m band, Kalman alpha, mu-hat | 10.05 (6.7) | 7.96 (5.1) | 6.84 (4.6) | -1.33 (-3.1) / -1.67 (-1.9) / -1.03 (-0.9) | 19.3 / 11.7 / 8.8 |
| b1 GP, AR(1) alpha, mu=0 | 10.76 (5.4) | 6.02 (4.1) | 4.77 (3.7) | -0.62 (-0.9) / -3.60 (-7.2) / -3.11 (-4.0) | 35.8 / 17.4 / 8.7 |
| b1m GP, AR(1) alpha, mu-hat | 6.60 (4.4) | 5.42 (3.5) | 4.65 (2.9) | -4.78 (-3.6) / -4.20 (-2.8) / -3.22 (-1.9) | 27.6 / 14.3 / 11.0 |
| b2 GP, Kalman alpha, mu=0 | 11.47 (6.3) | 10.18 (5.0) | 8.95 (4.3) | +0.10 (+0.2) / +0.55 (+1.1) / +1.08 (+1.9) | 43.3 / 28.1 / 19.3 |
| b2m GP, Kalman alpha, mu-hat | 7.28 (4.8) | 5.60 (3.6) | 4.88 (3.0) | -4.10 (-3.5) / -4.02 (-3.0) / -3.00 (-1.9) | 33.6 / 18.2 / 13.9 |
| c frozen signal, inverse-variance weights | 8.70 (8.2) | 6.97 (5.9) | 5.23 (4.0) | -2.67 (-3.6) / -2.66 (-3.5) / -2.64 (-3.4) | 26.7 / 26.7 / 26.7 |
| d frozen signal, theory entry threshold, no hysteresis | 10.50 (5.8) | 7.76 (5.0) | 4.94 (4.1) | -0.88 (-2.2) / -1.86 (-3.7) / -2.93 (-2.5) | 19.7 / 11.0 / 9.2 |

Decomposition of the difference (net = gross - cost x turnover; gross difference in %/yr):

| Variant | Cost | Net diff | Gross diff | Turnover diff (units/yr) |
|---|---|---:|---:|---:|
| a1 | 2x | +0.79 | -1.08 | -14.4 |
| a1 | 3x | +0.77 | -2.89 | -18.8 |
| a2 | 2x | +0.23 | -1.43 | -12.7 |
| a2 | 3x | +1.41 | -1.43 | -14.6 |
| b2 | 3x | +1.08 | -0.41 | -7.7 |

Every positive net difference comes from fewer trades: the band gives up 0.4 to 2.9 points of gross carry and saves more in cost.

### 4.3 Results: WFH (180 out-of-sample days, one fit on the first half)

| Variant | 1x net % (t) | 2x net % (t) | 3x net % (t) | 1x / 2x / 3x vs frozen, %/yr (NW t20) | turnover/yr 1x / 2x / 3x |
|---|---|---|---|---|---|
| frozen R549 rule | 10.46 | 8.35 | 6.23 | 0 | 32.6 (all) |
| a1 band, AR(1) alpha, mu=0 | 10.07 (4.2) | 9.07 (3.3) | 7.15 (2.9) | -0.40 (-1.0) / +0.72 (+0.9) / +0.92 (+0.7) | 23.1 / 14.6 / 11.0 |
| a1m band, AR(1) alpha, mu-hat | 5.64 (4.9) | -2.88 (-1.5) | -4.15 (-1.7) | -4.82 (-3.1) / -11.22 (-2.8) / -10.38 (-2.2) | 14.4 / 5.9 / 4.7 |
| a2 band, Kalman alpha, mu=0 | 10.39 (4.5) | 8.76 (3.7) | 8.14 (3.4) | -0.07 (-0.2) / +0.41 (+0.7) / +1.91 (+2.4) | 27.8 / 21.2 / 16.6 |
| a2m band, Kalman alpha, mu-hat | 5.72 (4.7) | 0.91 (0.5) | -3.29 (-1.7) | -4.74 (-3.3) / -7.44 (-2.4) / -9.52 (-2.3) | 16.2 / 6.9 / 5.9 |
| b1 GP, AR(1) alpha, mu=0 | 7.15 (3.3) | 1.34 (1.8) | 0.46 (0.9) | -3.31 (-4.2) / -7.01 (-3.5) / -5.77 (-2.3) | 30.7 / 8.5 / 1.5 |
| b1m GP, AR(1) alpha, mu-hat | -3.22 (-1.3) | -4.17 (-1.6) | -4.67 (-1.6) | -13.68 (-3.1) / -12.52 (-2.7) / -10.90 (-2.2) | 8.3 / 7.8 / 7.0 |
| b2 GP, Kalman alpha, mu=0 | 10.24 (4.1) | 8.61 (3.0) | 5.42 (2.5) | -0.22 (-0.5) / +0.26 (+0.4) / -0.81 (-1.0) | 50.8 / 31.1 / 21.1 |
| b2m GP, Kalman alpha, mu-hat | -2.45 (-1.4) | -4.19 (-1.5) | -4.54 (-1.6) | -12.91 (-3.5) / -12.53 (-2.6) / -10.77 (-2.2) | 16.9 / 9.1 / 7.9 |
| c frozen signal, inverse-variance weights | 8.58 (4.1) | 6.64 (2.9) | 4.71 (1.9) | -1.88 (-1.7) / -1.70 (-1.6) / -1.52 (-1.4) | 29.8 / 29.8 / 29.8 |
| d frozen signal, theory entry threshold, no hysteresis | 9.38 (3.6) | 6.01 (3.2) | 4.96 (3.1) | -1.09 (-1.8) / -2.33 (-2.8) / -1.27 (-0.9) | 23.8 / 11.4 / 6.9 |

### 4.4 How much survives: in-sample fit versus walk-forward

Same days, difference against the frozen rule, %/yr (NW t). In-sample (parameters from the whole window):

ORACLE30 (days 90-360):

| Variant | 1x vs frozen (t) | 2x vs frozen (t) | 3x vs frozen (t) |
|---|---|---|---|
| a1 band, AR(1) alpha, mu=0 | -0.49 (-1.4) | -0.18 (-0.5) | +2.20 (+4.3) |
| a1m band, AR(1) alpha, mu-hat | -0.25 (-0.9) | +0.23 (+0.5) | +1.07 (+1.4) |
| a2 band, Kalman alpha, mu=0 | -0.27 (-0.8) | +0.37 (+1.0) | +1.62 (+3.0) |
| a2m band, Kalman alpha, mu-hat | -0.18 (-0.6) | +0.41 (+1.0) | +1.39 (+2.0) |
| b1 GP, AR(1) alpha, mu=0 | +0.11 (+0.3) | +0.29 (+0.5) | +0.25 (+0.6) |
| b1m GP, AR(1) alpha, mu-hat | -1.49 (-2.6) | -1.54 (-2.0) | -0.53 (-0.6) |
| b2 GP, Kalman alpha, mu=0 | -0.34 (-0.8) | -0.06 (-0.1) | +0.96 (+2.4) |
| b2m GP, Kalman alpha, mu-hat | -0.67 (-1.5) | -0.57 (-0.9) | -0.07 (-0.1) |
| c frozen signal, inverse-variance weights | -2.92 (-4.2) | -2.77 (-4.0) | -2.61 (-3.7) |
| d frozen signal, theory entry threshold, no hysteresis | -0.99 (-2.8) | -2.24 (-3.7) | -2.75 (-2.4) |

ORACLEH (days 181-360):

| Variant | 1x vs frozen (t) | 2x vs frozen (t) | 3x vs frozen (t) |
|---|---|---|---|
| a1 band, AR(1) alpha, mu=0 | -0.44 (-0.9) | +0.10 (+0.2) | +2.39 (+3.5) |
| a1m band, AR(1) alpha, mu-hat | -0.11 (-0.3) | +0.45 (+0.7) | +1.26 (+1.2) |
| a2 band, Kalman alpha, mu=0 | -0.05 (-0.1) | +0.90 (+2.2) | +2.19 (+3.2) |
| a2m band, Kalman alpha, mu-hat | +0.08 (+0.2) | +0.95 (+2.0) | +1.92 (+2.2) |
| b1 GP, AR(1) alpha, mu=0 | +0.19 (+0.3) | +0.00 (+0.0) | +0.82 (+1.8) |
| b1m GP, AR(1) alpha, mu-hat | -1.98 (-2.4) | -2.16 (-2.0) | -1.04 (-0.8) |
| b2 GP, Kalman alpha, mu=0 | -0.19 (-0.3) | -0.15 (-0.3) | +0.82 (+1.5) |
| b2m GP, Kalman alpha, mu-hat | -0.71 (-1.1) | -1.04 (-1.1) | -0.32 (-0.3) |
| c frozen signal, inverse-variance weights | -3.04 (-3.0) | -2.83 (-2.8) | -2.61 (-2.6) |
| d frozen signal, theory entry threshold, no hysteresis | -1.24 (-2.6) | -1.17 (-1.8) | -0.49 (-0.5) |

| Candidate, 3x | In-sample gain | Walk-forward gain | Share kept |
|---|---:|---:|---:|
| a1 (WF30) | +2.20 (t 4.3) | +0.77 (t 1.2) | 35 % |
| a2 (WF30) | +1.62 (t 3.0) | +1.41 (t 2.9) | 87 % |
| b2 (WF30) | +0.96 (t 2.4) | +1.08 (t 1.9) | 113 % |
| a1 (WFH) | +2.39 (t 3.5) | +0.92 (t 0.7) | 38 % |
| a2 (WFH) | +2.19 (t 3.2) | +1.91 (t 2.4) | 87 % |
| b2 (WFH) | +0.82 (t 1.5) | -0.81 (t -1.0) | none |

At 1x and 2x even the in-sample gains are small: at most +0.41 %/yr over days 90-360 and +0.95 over the second half (t 2.2 at best), and mostly
negative, so there is little to keep. At 3x the Kalman band keeps most of a small gain, and that is the only place any gain stays.

Sensitivity to the hazard in `beta` (a1 with `mu`-hat, WF30; compare the 1 per year row of the table above): negligible.

| Variant | 1x vs frozen (t) | 2x vs frozen (t) | 3x vs frozen (t) |
|---|---|---|---|
| a1m, hazard 0 | -2.27 (-3.5) | -2.79 (-2.3) | -1.81 (-1.1) |
| a1m, hazard 1/90 d | -2.19 (-3.3) | -2.50 (-2.1) | -1.84 (-1.2) |

### 4.5 Why the forecasting gain does not become a trading gain

One-step-ahead forecast skill of `G_d` on the 271 out-of-sample days (3,329 coin-days, R-squared against a zero forecast):
AR(1) `mu = 0` 0.688, Kalman `mu = 0` 0.697, AR(1) with `mu`-hat 0.680, Kalman with `mu`-hat 0.686, last value 0.673,
**R549's trailing 14-day mean 0.492**. The 14-day mean is a poor one-day forecast (its squared error is 67 % above the Kalman filter's) and still
trades as well as the best filtered rules at 1x. What it does is filter out the fast component that earns less than it costs
to trade. Better forecasts of the fast part cost more than they earn, which is what the theory says: with `c` of 6.5 bp
and a median half-life of 3 days the break-even is about 10 %/yr of `alpha` (section 3).

## 5. Trial ledger and deflation

Every run that produced a performance or forecast number is counted.

| Group | Runs |
|---|---:|
| Candidate strategy configurations: WF30 10 variants x 3 costs = 30; WFH 30; ORACLE30 30; ORACLEH 30; hazard sensitivity 2 x 3 = 6 | **126** |
| Frozen-rule benchmark on the evaluation days (WF30, WFH, 3 costs each) | 6 |
| Reproduction of the R549 portfolio with my engine | 1 |
| Forecast-skill diagnostics (4 model forecasts, last value, 14-day mean; the zero forecast is the baseline) | 6 |
| **Total ledger** | **139** |

Not counted as trials but disclosed: whole-window AR(1) and Kalman fits for 13 coins (descriptive), walk-forward parameter fits (13 coins x 9 refits x 2 mean modes, plus the half-split),
the GP calibration grid (simulated data, about 70 parameter pairs per coin, refit and cost), a numerical check of the
position set, and the BTC simulation of section 2.4. Earlier launches of the backtest, before the final design, were killed by the sandbox and printed only timing lines. The `mu`-hat variants and the hazard value were added after I saw the simulated result of section 2.4 and
before any backtest number existed. Design choices made a priori: hazard 1 per year, 90-day burn-in, 30-day refit, 45-pair
minimum, `{-1, 0, +1}` positions, the three cost levels.

**Deflation.** Test statistic: NW t (lag 20) of the paired daily difference against the frozen rule.

- Bonferroni with `K = 126` (one-sided 5 %): critical t = **3.35**. With only the 66 walk-forward configurations (excluding the 60 in-sample
  ones) it is 3.17; with only the 36 `WF30` ones, 2.99. Best walk-forward t = 2.93 (a2, 3x, WF30): **p = 0.0017 raw, 0.21 Bonferroni at
  K = 126**; the WFH a2 3x row has t = 2.42, Bonferroni p = 0.98. Nothing passes at any K from 36 up.
- The in-sample ORACLE30 a1 row at 3x has t = 4.34 (Bonferroni 0.001) and ORACLEH a1 3x has t = 3.54 (0.025). These use parameters fitted on the
  evaluation days and do not count as evidence.
- Deflated Sharpe ratio (`lab.inference.dsr`, paired-difference series, `n_trials = 126`, trial Sharpes from all 126 series: mean -0.19, sd 0.27 per day): **0.00 for every configuration.**
  The best configuration has an annualised paired Sharpe of 3.3 (0.17 per day) against the expected maximum of about 0.52 per day under no skill.
  The DSR is dominated by the wide spread across the 126 designs, which include several that lose 10 %/yr; a narrower family would deflate less, and
  Bonferroni is the cleaner statement here.

## 6. Conclusion and what a forward lane would need

**Nothing survives.** The theory makes four statements that the data support and one that it does not:

1. Supported: the right cost-aware rule has two thresholds with hysteresis, and the entry threshold is about twice R549's 5 %/yr at 1x.
2. Supported: the benefit of the band is lower turnover (27 to 8-14 units/yr).
3. Supported: a persistent-mean model fitted on the past fails (regime change, section 2.5).
4. Supported: GP partial adjustment is the wrong tool for a flat linear fee.
5. **Not supported:** that any of this beats the frozen rule at the cost the lanes assume (1x/2x). The paired differences at 1x and 2x are -0.5 to +0.8 %/yr with t between -1.1 and +1.4 for the `mu = 0` bands.

R549's rule is close to what the theory would choose given its inputs: a smoothed signal, a low threshold, positions held for
weeks. The one extra idea in the theory, holding the last sign instead of going flat inside the band, is worth at most about
+1.4 %/yr and only if costs are 3x the assumed level.

**No frozen-lane design is proposed.** For reference only, the arithmetic a lane would face: the best walk-forward configuration has a standard error of
0.48 %/yr over 271 days (1.41 / 2.93). A single pre-registered test of a **true** +1.4 %/yr at one-sided 5 % with 80 % power needs about 190 days
of new data at that standard error. If the effect is only the winner's-curse-corrected 0.5 %/yr, it needs about 1,560 days (4.3 years). The configuration also needs a stress cost
level (3x, 19.5 bp per unit) to show anything, a level the lab treats as a sensitivity, not a decision. That is a poor use of a forward lane.

## 7. Limits of this analysis

- Seen data, one year, 13 coins of which 3 enter late; effective sample for any variant is about the 4 to 6 liquid coins plus
  a few high-variance ones. The NW lag 20 t statistics are still optimistic for series with 3-to-10-day persistence in positions.
- The comparison is funding only, as in R549. Price legs, margin, venue risk, the Bitstamp unit and payment rule stay unverified.
- The frozen-rule benchmark on these windows is 11.4, 9.6, 7.9 %/yr (WF30, 1x/2x/3x) and 10.5, 8.3, 6.2 (WFH), higher than the
  full-window 9.95, 8.35, 6.74 because the evaluation starts after the weakest early months. Differences, not levels, are the result.
- The Gaussian kernel, the constant-parameter `phi` within a refit period, and the 241-point grid (threshold error about a grid step, 0.04
  stationary sd) are approximations. The Zhang & Zhang paper itself and the full Elliott et al. paper were not read.
