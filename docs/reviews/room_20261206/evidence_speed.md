# Evidence speed (axis C): deciding sooner without cheating

- **Asked (2026-12-06):** the lab's binding constraint is time to evidence. Find sound ways to decide earlier, build
  the tool, apply it read-only to the frozen forward lanes, and write the protocol for new lanes.
- **Code and tests:** `lab/evidence.py` (pure functions, no data access), `tests/test_evidence.py` (53 tests, about 30 s).
- **Frozen lanes keep their frozen rules.** Everything in section 4 is descriptive and changes no PREREG. It informs
  new lanes only.
- **Tags.** VERIFIED = computed or simulated by the code above in this session. SOURCE = read on the page cited.
  ASSUMED = an input I had to choose; it is named where used.

## 0. Result in one page

**The three R551 numbers** (R551 = `bitstamp_px_fwd`; same family-wise false-pass rate as its frozen rule, 0.0381 by
exact integration, the PREREG says "about 0.038"). "Days" are expected days to a decision (a pass, a futility stop,
or the end of the lane at day 365). The effect is the PREREG's own half effect (4.32 %/yr) and, in brackets, the full
in-sample effect (8.64 %/yr). Frozen rule: 262 days (197).

| Method | False-pass guarantee | Days saved, half (full) | Power by day 365, half (full), frozen is 0.61 (0.99) |
|---|---|---|---|
| Group sequential, Lan-DeMets O'Brien-Fleming spending, a look every 7 days | 0.0381 total, exact for a Gaussian walk | **11 (32)** | 0.63 (0.99) |
| Always-valid mixture (daily looks from day 30, tuned for day 180) | at most 0.0381 on every day forever; measured 0.018 by day 365 | **8 (62)** | 0.41 (0.97) |
| Pool with one more equal-Sharpe sleeve at correlation 0.17, same frozen schedule | 0.0381 | **17 (15)** | 0.82 (1.00) |

Reading it plainly:
- **Sequential monitoring moves days only when the effect is large.** At half effect it saves 8-11 days of 262. At
  full effect it saves 32-62 of 197. It cannot do more: Wald's SPRT, which minimises expected days, saves at most 37%
  at its own design effect (section 2.4), and the practical designs save 18-22%.
- **The always-valid test is the slowest to reach a given power.** At the same one-sided alpha 0.025 it needs about
  1.65-1.8 times the days of a fixed test sized for the true effect to reach 80% power (section 3). It earns its
  keep when the effect is unknown by a factor of 2 or more, which is the lab's normal state (decay 0.37-0.56).
- **Variance reduction and pooling shorten the clock; sequential rules only redistribute it.** The R551 expected-t=2
  time falls from 275 to 161 days with a second sleeve at correlation 0.17. R530's market-neutral balance already
  cut its needed days to 11-31% of the raw book (section 2.6).
- **A free option:** reserve 20% of alpha for an always-valid mixture after the planned horizon. Cost: the planned
  final bar rises from 2.02 to 2.11 (about 9% more days at the horizon). Gain: a lane at a decayed effect is not
  forced to end INCONCLUSIVE at its last look (section 5).

## 1. What the lab already had (extended, not duplicated)

| Item | Where | What it is | What `lab/evidence.py` adds |
|---|---|---|---|
| HAC half-normal mixture monitor, R512 | `lab/anytime.py:39-90`, `tests/test_anytime.py`, `research/intake/anytime_valid_20261119.md` | One-sided mixture over drift, ρ tuned for day 90, Newey-West σ, E >= 40, 30-day burn-in | The same closed form, vectorised (parity to 1e-9, tested); an invertible z-scale boundary; a continuous tuner; the always-valid cost table; the plan-plus-extension union |
| Bounded betting e-process, R489 / M479 | branch `origin/m479-anytime-monitor` (`lab/sequential.py`, row R489 exists only on that branch, not here) | Predictable betting capital with a declared loss bound; a monitor, not merged here | A vectorised betting e-process for Monte Carlo, and a betting confidence sequence (Waudby-Smith and Ramdas 2024) |
| Fixed looks with NW t | `scripts/forward_seq.py:22`, the PREREGs | Look schedules and flat bars | Exact family-wise alpha of any schedule by numerical integration; spending-function boundaries; expected days |
| Power tables | `docs/DIRECTION.md:117-127` | Days for an expected t of 2: 1,460 / 650 / 365 / 160 | `days_to_t` reproduces them (test) |
| Shrink and decay | `experiments/carry_reselect_v1/FINDINGS.md:59-71` | Realised shrink 0.556 pooled; per-decision ratios 0.00, 0.38, 0.52, 1.86; fixed rule 0.50, 0.29, 0.76; iid-t pick 0.372 | A robust prior from those ratios and a predictive pass probability |
| Correlations | `docs/strategies/STRATEGY_BOOK.md:19-22` | -0.04 (R508 vs R519, 343 days), median 0.17 over 12 pairs, about 0.35 in crash months | Effective number of independent bets as a function of them |

The lab's intake note found that exact betting with a loss bound was not faster than a fixed 90-day look on R508's
series, because the bound caps the bet (`research/intake/anytime_valid_20261119.md`, "Speed"). I did not reopen that;
the betting functions are here for bounded series and for confidence sequences, and the application below uses the
z-scale mixture, which is what R512 adopted.

## 2. Mathematics (derived, with the tests that check each claim)

Setting: daily series with mean μ and long-run sd σ; H0: μ <= 0, one-sided. After n days z_n = S_n / (σ √n) has mean
(μ/σ) √n. A fixed look at z = t needs n = (tσ/μ)² days. With annual Sharpe s and 365 days a year, n = 365 t² / s²:
Sharpe 1 gives 1,460 days for t = 2 (`tests`: `test_direction_table`).

### 2.1 Always-valid inference

- **Ville's inequality.** For a nonnegative supermartingale M with M_0 = 1, P(M_n >= 1/α for some n) <= α. Any rule
  "reject when M_n >= 1/α" is then valid at every stopping time, with continuous monitoring.
- **Gaussian mixture (Robbins; Howard et al. 2021).** For increments with mean <= 0 and sub-Gaussian proxy σ,
  exp(λ S_n/σ − λ² n/2) is a supermartingale for each λ >= 0. Mixing λ over a half-normal with scale ρ gives
  `log E_n = log 2 − ½ log a + ρ² s² / (2a) + log Φ(ρ s / √a)`, with s = S_n/σ and a = 1 + ρ² n
  (`mixture_log_e`; identical to `lab.anytime.halfnormal_log_e`). `mixture_z_boundary` inverts it: the z bar at day n
  at which E_n = 1/α. For α = 0.0381 and ρ tuned for day 180 the bar is 2.88-2.98 from day 90 to day 730, against 2.0
  for a fixed look. That gap is the price of looking every day for ever.
- **Two-sided confidence sequence.** The full normal mixture gives |S_n − nμ| < σ √((n + ρ⁻²)(log(1 + ρ² n) + 2 log(1/α)))
  (`gaussian_mixture_cs`); ρ² = (−2 log α + log(1 − 2 log α)) / n_opt is the Howard et al. tuning (`tune_gaussian_mixture_rho`).
- **Stitched bound (Howard et al. 2021, eq. 8 in the arXiv v4 text I read).** S_t >= 1.7 √(t (log log 2t + 0.72 log(5.2/α)))
  has probability at most α of ever occurring for 1-sub-Gaussian increments. `stitched_z_boundary`. It is
  nonparametric and looser than a tuned mixture (test: larger at the tuned day).
- **Betting (Waudby-Smith and Ramdas 2024).** For data in [lo, hi] rescaled to [0, 1], K_t(m) = Π (1 + λ_i (X_i − m))
  with predictable λ_i, capped at c/m (c = ½), is a nonnegative supermartingale when the mean is at most m. The plug-in rule
  `λ_t = min(c/m, √(2 log(2/α) / (σ̂²_{t−1} t log(1+t))))` is variance-adaptive. Hedged capital
  max(½ K⁺, ½ K⁻) >= 1/α rejects m; the set of m not rejected is a time-uniform CS (`betting_confidence_sequence`).
  Exact for any distribution on the bounded range, under the conditional null. Dependence breaks the unconditional
  claim, as the lab's note found (size 0.068 at AR +0.2 for raw betting).
- **Safe testing (Grünwald, de Heide, Koolen).** Not read here; the statements below are the lab intake note's
  ("Several lanes at once"). The e-value view: an e-process is a safe test; products of e-values of
  conditionally independent lanes are e-values, averages with pre-set weights are e-values under any dependence. That
  is why pooling by pre-registered weights is allowed and post-hoc picking is not.

### 2.2 Group-sequential boundaries

- **Spending.** Choose a nondecreasing spending function f with f(1) = α. At look k the bound b_k solves
  P(first crossing at look k) = f(t_k) − f(t_{k−1}) for the walk B(t) = W(t) + θ t. The Lan-DeMets O'Brien-Fleming type
  is f(t) = 2(1 − Φ(z_{α/2} / √t)); Pocock type is α ln(1 + (e − 1) t). The look times need not be fixed in advance.
- **Computation.** `gs_boundaries` integrates the density of B on the continuation region with a trapezoid grid and
  a root finder; `gs_stop_probs` gives the per-look crossing probabilities under any drift, with binding futility.
- **Checks (VERIFIED).** Three equal looks at α = 0.025 reproduce the published 3.710 / 2.511 / 1.993 (Lan-DeMets
  OBF) and 3.471 / 2.454 / 2.004 (classical O'Brien-Fleming), Pocock constants 2.178 (K=2), 2.289 (K=3), 2.413 (K=5).
  The alpha spent per look agrees with 400,000 simulated walks to 4 Monte Carlo standard errors
  (`test_alpha_spent_agrees_with_simulation`); with drift and futility to 4e-3 (`..._under_drift_and_futility`).
- **Price of looks (VERIFIED, α = 0.025, power 0.8).** Maximum sample relative to one fixed test, and expected sample
  at the design effect and at 1.5 times it, in units of the fixed-test sample at the design effect:

  | Design | Max sample | Expected, design effect | Expected, 1.5 x effect | Fixed test sized for 1.5 x |
  |---|---|---|---|---|
  | OBF, 3 looks | 1.013 | 0.866 | 0.699 | 0.444 |
  | OBF, 5 looks | 1.025 | 0.824 | 0.631 | 0.444 |
  | OBF, 20 looks | 1.046 | 0.781 | 0.566 | 0.444 |
  | Pocock, 3 looks | 1.170 | 0.819 | 0.560 | 0.444 |
  | Pocock, 5 looks | 1.213 | 0.796 | 0.502 | 0.444 |
  | Pocock, 20 looks | 1.266 | 0.774 | 0.449 | 0.444 |

  OBF buys the early exit almost for free at the end: more looks cost 1-5% more maximum days. Pocock exits earlier at
  a large effect and pays 17-27%.

### 2.3 Flat bars are group-sequential designs too

The frozen lanes use flat bars at a few looks. The exact family-wise false-pass rate by integration (`gs_stop_probs`):
- R551, z >= 2.0 at 180 and 365 days: **0.0381** (PREREG says 0.038; test also checks 2 × 0.02275 − P(both) from the
  bivariate normal at correlation √(180/365)).
- R530 and R463, p < 0.01 at 20 and p < 0.04 at 30 traded weekends, taken as z >= 2.326 and 1.751: **0.0425**, below the
  0.05 the PREREG says the looks sum to.
- R278 and R390, z >= 2.5 at 90 and 180 days: **0.0109 per book**. Bonferroni at 0.05/6 was the stated reason for 2.5;
  the per-book family rate is 0.0109 and three books together are at most 0.0325.

### 2.4 The ceiling on what sequential rules can save

Wald's SPRT of μ = 0 against μ = δ₁σ minimises expected days at both hypotheses. At α = 0.025 and power 0.8 its
expected days at the design effect are `wald_sprt_asn` = 0.626 of the fixed test's (491 vs 784 days at δ₁ = 0.1);
at 1.5 times the design effect 0.415 (a fixed test sized for the true 1.5 × effect needs 0.444); at the null 0.37; at
half the design effect 0.70, with power 0.31 (the fixed test has 0.29 there). Wald's formula ignores overshoot and understates the simulated value by 4-6% at these settings (tested).
No 20-look OBF design beats it (`test_no_sequential_design_beats_the_sprt_bound`). So the ceiling is a saving of about
37% at the design effect, and it shrinks off that effect. A plain schedule gets 18-22%.

### 2.5 What always-valid costs, in days (VERIFIED by simulation, α = 0.025)

`anytime_vs_fixed`: effect set so a fixed test of n_equiv days has 80% power; mixture tuned for day 90, daily looks,
10,000 paths. Ratios are against the fixed test sized for that effect.

| True effect / effect of the 365-day test | n_equiv (days) | Mixture median pass day / n_equiv | Mixture day for 80% power / n_equiv |
|---|---|---|---|
| 0.75 | 649 | 1.00 | 1.82 |
| 1.0 | 365 | 0.96 | 1.74 |
| 1.5 | 162 | 0.94 | 1.68 |
| 2.0 | 91 | 0.96 | 1.66 |
| 3.0 | 41 | 1.06 | 1.70 |

Measured size by 1,500 days is 0.017 for a nominal 0.025: the rule keeps alpha it never spends. Against a fixed test
sized for the true effect the mixture needs 66-82% more days for 80% power and about the same for 50%. Against a
test sized for twice the true effect (4 times the days) it is faster. The lab plans at half the in-sample effect and
the realised ratios run 0.00-1.86, so effect size is uncertain by more than 2 in both directions.

### 2.6 Variance reduction and pooling

- **Control variate / CUPED.** For a control x with known mean μ_x, y_adj = y − θ (x − μ_x) has the same mean as y and
  variance (1 − ρ²) Var y at θ = Cov(x, y)/Var(x). Equivalent days: multiply by (1 − ρ²) (`cuped_variance_ratio`,
  `cuped_ess`). **The control's mean must be fixed ahead of time** (0 for a hedge leg that earns nothing in
  expectation, the pre-period mean for a pre-period covariate): a control mean wrong by d biases the adjusted mean by
  +θ d (test: mutation). Fit θ on earlier days for an exact test; on the same days it is asymptotically right.
- **R530's balancing is a control variate with θ = 1 on the market leg.** Weekend SD fell from 49.7 to 27.7 bp in
  sample A and from 106.1 to 35.9 in B (`docs/reviews/reflection_20261125_power.md`, quoted in
  `experiments/xyzbal_fwd/PREREG.md:28-36`). That is ρ = 0.83 and 0.94 and days ×0.31 and ×0.11 (3.2 and 8.8 times
  fewer weekends). R463 to R530 on the PREREG power-section figures (SD 67 to 32) is ρ = 0.88 and days ×0.23.
- **Post-stratification.** With known stratum shares (weekend 2/7, weekday 5/7) `stratified_mean` is unbiased for the
  population mean when the sample over-represents one stratum, and reduces variance by the between-strata share.
- **Effective sample size.** AR(1): n (1 − φ)/(1 + φ); general: n / (1 + 2 Σ (1 − k/(L+1)) ρ_k), the same Bartlett
  estimator as `lab.anytime.long_run_sd` (identical to 9 places, tested). Positive autocorrelation shrinks the days
  that count: φ = 0.3 turns 365 days into 196.
- **Pooling.** Pool K sleeves with weights fixed ahead (equal risk, w_i = 1/σ_i). With equal Sharpe s and common
  correlation ρ, the pooled Sharpe is s √K_eff and the days to t = 2 fall by the factor K_eff:

  K_eff = K / (1 + (K − 1) ρ), and K_eff < 1/ρ however large K is.

  | K | ρ = -0.04 (R508/R519) | ρ = 0 | ρ = 0.17 (median of 12 pairs) | ρ = 0.35 (crash months) | ρ = 0.68 (R463/R530) |
  |---|---|---|---|---|---|
  | 2 | 2.08 | 2.00 | 1.71 | 1.48 | 1.19 |
  | 3 | 3.26 | 3.00 | 2.24 | 1.76 | 1.27 |
  | 5 | 5.95 | 5.00 | 2.98 | 2.08 | 1.34 |
  | 12 | 21.4 | 12.0 | 4.18 | 2.47 | 1.42 |
  | limit | | | 5.9 | 2.9 | 1.5 |

  Time to t = 2 is the single-sleeve time divided by K_eff. With max-Sharpe weights the pooled Sharpe is
  √(μ' Σ⁻¹ μ), an upper bound; it uses the unknown means, so it is a planning number and never a test
  (`test_max_sharpe_dominates_other_weights`). A pooled test asks "does the average sleeve earn", and a sleeve that
  loses is diluted, not exposed; per-sleeve claims need their own tests with a K/α bar or e-BH (the lab's intake note,
  "Several lanes at once"). The 12-pair median 0.17 is a correlation of daily funding nets, and the crash-month 0.35
  is the one that matters when evidence is scarce, so the planning value should be 0.35.

### 2.7 Bayesian layer (prices a decision; controls no error)

- **Prior from the lab's decay history.** The realised out-of-sample / in-sample ratios of R541's decisions
  (`experiments/carry_reselect_v1/FINDINGS.md:59-71`) are 0.00, 0.38, 0.52, 1.86, 0.50, 0.29, 0.76 (pooled 0.556 and
  the fixed rule). `shrink_prior_from_ratios` gives median 0.50 and a robust sd of 0.31 (1.4826 × MAD, so the 1.86 does
  not set it). Applied to R551: forward effect ~ N(4.32, 2.85²) %/yr, which puts 6.5% of the prior below zero; the
  PREREG's own forecast uses a half effect with a 0.35 prior that the effect is real, which is more pessimistic about
  the sign and less about the size.
- **Predictive pass probability** (`predictive_pass_prob`): given n_now days at mean x̄, integrate the effect over
  its posterior, then the future days. Calibration is tested by drawing the effect from the prior (mean predicted
  probability equals the realised pass frequency to 0.005; a prior twice too optimistic fails by more than 0.15).
- **Use.** As a futility rule only. Stopping a lane early for futility cannot raise the false-pass rate, so a Bayesian
  continue-or-stop number is allowed there and nowhere else. Example for R551 at day 90 (prior above, bar z = 2.0 at day
  365): an observed 90-day mean of 0 gives a predictive pass probability of 0.24 (flat prior: 0.13); a mean of -2 %/yr
  gives 0.13 (0.04); 4 %/yr gives 0.57; 9 %/yr gives 0.90. The frozen futility stop at a 2x net <= 0 therefore ends a
  lane that still has about a one-in-four chance. That is conservative in the right direction for money, and it
  shows the number a PREREG could print.

## 3. Method comparison convention

For each frozen design: the effect is a daily mean μ and long-run sd σ per unit (day or traded weekend), the looks and
bars are the PREREG's, and `compare_methods` reports for each method the exact or simulated false-pass probability
with futility non-binding (the guarantee), power, expected units to a decision, and the first look at which P(pass)
reaches 0.5 and 0.8. Futility stops are those the PREREG states (binding in the power and days). Methods:
- `frozen`: the PREREG looks and bars (exact integration).
- `gs_obf_same`: OBF spending at the same looks, total alpha equal to the frozen family rate.
- `gs_obf_step`, `gs_pocock_step`: spending with a look every 1/52 of the horizon (weekly for a year), plus the
  frozen futility looks.
- `anytime`: half-normal mixture, daily from the burn-in (30 days; 5 traded weekends), tuned at the first PASS look,
  alpha equal to the frozen family rate (Monte Carlo, 20,000 paths, seed 0, common random numbers).
- `pool_k2_rho`: the frozen schedule on the pool of this lane and one more sleeve with the same Sharpe, at ρ = -0.04,
  0.17 and 0.35. **That second sleeve is hypothetical**; no such sleeve exists for any of these lanes.

**Calibration against the lab's own simulations (VERIFIED).** These are normal-theory numbers; the PREREGs used
resampling or windows, so they should agree roughly and where they do not the gap is named.
- R551: at half effect P(pass by 180) = 0.348 and by 365 = 0.614 here; PREREG forecast 0.35 and 0.62 (the t test alone).
- R530: half effect power 0.912 and P(pass by 20) = 0.59; PREREG resampling 92% and 63%.
- R463: full effect power 0.827; PREREG resampling 87% (51% at the 20th weekend; here 45%).
- R390: at R286's 2020 strength P(pass at 90) = 0.33; PREREG "roughly one in three".
- R278: per-book P(pass at 90) at the in-sample effect is 0.24 (A), 0.84 (B), 0.68 (C) here against 62%, 80%, 95% of
  in-sample windows in the PREREG. The windows come from a series whose mean moves between regimes, which an
  iid constant-mean model does not have; A and C are where the two differ most. Read the R278 rows as the frozen
  schedule under a constant effect.

## 4. Applied to the frozen designs (descriptive, read-only; no data file, journal, PREREG or registry row touched)

Inputs and their sources (ASSUMED where marked). The long-run sd is derived from a quoted t statistic where the
PREREG gives one: sd = (mean / t) √n.

| Lane | Looks and bars (SOURCE) | Effect inputs | Family false-pass rate |
|---|---|---|---|
| R551 | futility 90 days (2x net <= 0); PASS at z >= 2.0 at 180 and 365 (`experiments/bitstamp_px_fwd/PREREG.md`, "Window and the three looks") | 8.64 %/yr, NW t 4.58 at 361 days (`experiments/bitstamp_px_v1/FINDINGS.md:9`), so SE 1.89 %/yr and long-run sd 9.82 bp/day; half effect 4.32 | 0.0381 |
| R530 | futility at 15 weekends; PASS p < 0.01 at 20, p < 0.04 at 30 (`experiments/xyzbal_fwd/PREREG.md:104-114`) | PREREG power section: half effect 18.2 bp, SD 32 bp a weekend (`:125-138`); full 36.4. 7.25 days a traded weekend (ASSUMED from the PREREG dates: 20th weekend about 2027-04-30, 30th about 2027-07-09) | 0.0425 |
| R463 | same schedule (`experiments/xyzwknd_fwd/PREREG.md:96-110`) | PREREG power section: +33 bp, SD 67 bp a traded weekend (`:123-129`); half 16.5 | 0.0425 |
| R278 books A, B, C | FAIL at 90 if 1x mean <= 0; PASS z >= 2.5 at 90 and 180 (`experiments/xfund_fwd/PREREG.md:117-131`) | bp/day (sd): A 1.77 (9.3), B 1.73 (4.7), C 4.46 (14.3), R275's 2025-26 days before fills (`:21-23`) | 0.0109 per book |
| R390 | same bars (`experiments/xfund_bg_fwd/PREREG.md:119-131`) | R286's 2020 strength: +0.78 bp/day, NW t 4.03 over 345 days, so sd 3.60 bp/day (the PREREG says expected t 2.1 at 90 days; here 2.06) (`:157-158`). Second case: +4.79 bp/day with sd 18.2 derived so that P(pass at 90) matches the PREREG's 51% (`:147`), which makes that case circular as a check | 0.0109 |

Units below: R551, R278, R390 in days; R530 and R463 in traded weekends (× 7.25 for days). `E` = expected units to a
decision. `P90`/`P180`/`P365` or `P15`/`P20`/`P30` = P(pass by that look).

### 4.1 R551 `bitstamp_px_fwd` (effect 4.32 %/yr, then 8.64)

Half effect (expected t at 365 days 2.30; days to expected t = 2: **275**):

| Method | False-pass | Power by 365 | E days | Pass by 180 | Median pass day | Day for 80% |
|---|---|---|---|---|---|---|
| frozen (flat 2.0 at 180, 365) | 0.0381 | 0.614 | 262 | 0.35 | 365 | not reached |
| OBF, same looks | 0.0381 | 0.650 | 302 | 0.13 | 365 | not reached |
| OBF, weekly looks | 0.0381 | 0.634 | 251 | 0.13 | 308 | not reached |
| Pocock, weekly looks | 0.0381 | 0.560 | 229 | 0.27 | 322 | not reached |
| always-valid mixture | <= 0.0381 forever (0.018 by 365) | 0.410 | 254 | 0.20 | not reached | not reached |
| pool of 2, ρ = -0.04 | 0.0381 | 0.885 | 235 | 0.63 | 180 | 365 |
| pool of 2, ρ = 0.17 | 0.0381 | 0.824 | 245 | 0.54 | 180 | 365 |
| pool of 2, ρ = 0.35 | 0.0381 | 0.772 | 251 | 0.48 | 365 | not reached |

Full effect (expected t at 365 days 4.61; days to expected t = 2: **69**):

| Method | Power by 365 | E days | Pass by 90 | Pass by 180 | Median pass day | Day for 80% |
|---|---|---|---|---|---|---|
| frozen | 0.986 | 197 | 0.00 | 0.89 | 180 | 180 |
| OBF, same looks | 0.987 | 230 | 0.04 | 0.69 | 180 | 365 |
| OBF, weekly looks | 0.986 | 165 | 0.04 | 0.67 | 161 | 210 |
| Pocock, weekly looks | 0.982 | 118 | 0.43 | 0.82 | 105 | 175 |
| always-valid mixture | 0.967 | 135 | 0.36 | 0.73 | 118 | 205 |
| pool of 2, ρ = 0.17 | 0.999 | 182 | 0.00 | 0.99 | 180 | 180 |

- The frozen look at day 90 cannot pass; a run at the full effect with a weekly OBF rule stops at a median of 161 days
  instead of 180, and one with a Pocock rule at 105.
- **What R551 would need (80% power at its own final bar, z = 2.0 at 365 days) at half effect:** a mean of
  1.46 bp/day against the 1.18 bp/day available, a factor of 1.23 on the signal-to-noise ratio. That is K_eff 1.52 (a
  second sleeve at ρ <= 0.35 with R551's Sharpe) or a control variate with ρ = 0.59. Without either, 80% power at the
  frozen bar takes 556 days.
- **Always-valid beyond 365 days (half effect, same α):** P(pass) 0.42 by day 365, 0.74 by 730 and 0.91 by 1,095;
  median pass day about 440; 80% power at day about 830; 61% power (the frozen rule's 365-day power) at day 558. The frozen lane
  ends at 365; the mixture would keep reading.
- **Prior-predictive** (forward effect ~ N(4.32, 2.85²) %/yr, section 2.7; futility 90/180 binding): frozen P(pass by
  365) = 0.565 and 236 expected days; OBF weekly 0.575 and 223.
- **Not modelled for any method:** the extra conditions of the frozen PASS (both halves positive, net after removing
  the ten best days positive), look 1's bootstrap bar, and the 3% coverage rule. They lower the power of the frozen
  rule and of any rule that kept them, so the frozen days above are a lower bound. The lag-20 NW t is liberal for
  persistent positions (the PREREG's own note), which applies to every row.

### 4.2 R530 `xyzbal_fwd` and R463 `xyzwknd_fwd` (traded weekends)

| Lane, effect | Method | Power | E weekends | (days) | Pass by 15 / 20 / 30 |
|---|---|---|---|---|---|
| R530, half (18.2 bp, sd 32; days to expected t=2: 12.4 weekends) | frozen | 0.912 | 23.9 | 173 | 0.00 / 0.59 / 0.91 |
| | OBF, a look every weekend | 0.902 | 19.1 | 138 | 0.32 / 0.60 / 0.90 |
| | Pocock, every weekend | 0.850 | 16.3 | 118 | 0.50 / 0.66 / 0.85 |
| | always-valid (from weekend 5, 0.012 realised by 30) | 0.700 | 20.2 | 147 | 0.34 / 0.48 / 0.70 |
| | pool with a ρ = 0.17 sleeve | 0.989 | 21.6 | 157 | 0.00 / 0.84 / 0.99 |
| R530, full (36.4 bp) | frozen | 1.000 | 20.0 | 145 | 0.00 / 1.00 / 1.00 |
| | OBF, every weekend | 1.000 | 10.2 | 74 | 0.96 / 1.00 / 1.00 |
| | always-valid | 1.000 | 8.0 | 58 | 0.96 / 0.99 / 1.00 |
| R463, full (33 bp, sd 67) | frozen | 0.827 | 25.1 | 182 | 0.00 / 0.45 / 0.83 |
| | OBF, every weekend | 0.812 | 20.9 | 152 | 0.22 / 0.47 / 0.81 |
| | always-valid | 0.554 | 22.5 | 163 | 0.24 / 0.36 / 0.55 |
| | pool with a ρ = 0.17 sleeve | 0.961 | 22.8 | 165 | 0.00 / 0.71 / 0.96 |
| R463, half (16.5 bp) | frozen | 0.346 | 26.3 | 191 | 0.00 / 0.11 / 0.35 |
| | pool with a ρ = 0.17 sleeve | 0.506 | 26.5 | 192 | 0.00 / 0.19 / 0.51 |

- **R530 is already the efficient design.** Sequential rules save 5 weekends (36 days) at half effect and 10 weekends at
  full effect. The big step was the balance: the same weekends at R463's SD of 67 bp instead of R530's 32 bp need 4.4
  times the weekends.
- **R463 at half effect is a lane that mostly cannot decide:** power 0.35 at the frozen schedule. To reach 80% power at
  its bar at 30 weekends it needs a mean of 31.7 bp, 1.92 times the half effect: K_eff 3.7 or a control variate with
  ρ = 0.85. R530 already is that control variate (ρ = 0.88).
- **Pooling R463 with R530 gains almost nothing:** their weekend nets correlate 0.68 in sample
  (`experiments/xyzbal_fwd/PREREG.md:168`), so K_eff is 1.19. Pooling helps with sleeves that share no market.

### 4.3 R278 `xfund_fwd` books A, B, C and R390 `xfund_bg_fwd` (days)

Frozen schedule: z >= 2.5 at 90 and 180, 1x mean <= 0 at 90 stops. Per book, in-sample effect:

| Book | Exp. t at 90 / 180 | Frozen: power, E days, pass by 90 | OBF, 3-day looks: power, E | Pocock, 3-day looks: power, E | Always-valid: power, E | Pool with a ρ = 0.17 sleeve: power, E |
|---|---|---|---|---|---|---|
| R278 A | 1.81 / 2.55 | 0.547, 155, 0.24 | 0.579, 150 | 0.467, 142 | 0.317, 154 | 0.813, 139 |
| R278 B | 3.49 / 4.94 | 0.993, 104, 0.84 | 0.995, 94 | 0.986, 69 | 0.966, 80 | 1.000, 92 |
| R278 C | 2.96 / 4.18 | 0.958, 119, 0.68 | 0.965, 110 | 0.930, 89 | 0.860, 104 | 0.999, 98 |
| R390, 2020 strength | 2.06 / 2.91 | 0.680, 149, 0.33 | 0.710, 142 | 0.601, 132 | 0.446, 146 | 0.911, 128 |
| R390, 2025-26 strength | 2.50 / 3.53 | 0.859, 135, 0.50 | 0.878, 126 | 0.802, 111 | 0.675, 126 | 0.984, 110 |

- At half the effect the numbers fall to: A 0.13, B 0.51, C 0.37, R390 (2020) 0.17 power. The frozen lanes then end
  FAIL at 180 days with the effect still positive. R390 at half the 2020 strength needs 949 days for 80% power at its
  bar; at the full 2020 strength 237.
- **What each would need for 80% power at z = 2.5 and 180 days, at the in-sample effect:** A a factor 1.31 on the
  signal-to-noise ratio (K_eff 1.71 or a control variate with ρ = 0.65); R390 at 2020 strength 1.15 (K_eff 1.32, ρ = 0.49);
  B and C already clear it (0.68 and 0.80 of the available signal).
- **Pooling the three R278 books** (equal-risk weights, correlation unknown since I read no journal; grid shown):
  expected t at 90 days is 4.77 at ρ = 0, 4.12 at 0.17, 3.66 at 0.35 and 3.21 at 0.60, against 3.49 for the best
  single book and 1.81 for the weakest. Days to expected t = 2: 16, 21, 27, 35. A pooled test answers a different
  question (does the family earn) than the three per-book verdicts the PREREG freezes.
- **Always-valid reads worse than fixed here** because the horizon is only 180 days: the mixture is tuned for day 90 and
  uses 0.0044 of its 0.0109 alpha by day 180.

## 5. Evidence protocol for new lanes

Order matters: spend design effort on information first, then on how it is read.

1. **Raise information per day before freezing** (the largest, safest gain).
   - Build the lane market-neutral where a hedge leg exists; report the control-variate ρ² on seen data and the days
     it saves (R530: ×0.31 and ×0.11). Fix the control's mean (0 for a pure hedge) and θ in the PREREG.
   - Stratify known calendar structure (weekend/weekday) with fixed shares.
   - Pool pre-registered sleeves into one decision series with equal-risk weights fixed before the first scored day.
     Plan with ρ = 0.35 (crash months), not 0.17 or -0.04: K_eff is then 1.48 for 2 sleeves and 1.76 for 3, and it
     can never pass 2.9. A second sleeve at ρ = 0.68 (R463 beside R530) adds 19% to K_eff and is not worth its cost. Sleeves are removed
     only by a rule written in the PREREG, never after reading.
   - Report ESS, not n: a persistent series (AR φ = 0.3) has 54% of its days.
2. **Read it with a group-sequential rule.** Total one-sided alpha 0.025 for a lane (0.0381 where a lane deliberately
   matches the frozen R551 family); Lan-DeMets OBF spending; a look every week; the planned horizon sized for **half** the
   in-sample effect at 80% power (the lab's decay prior: median ratio 0.50). Futility stays non-binding in the alpha
   (a futility stop can only lower the false-pass rate) and may use the predictive pass probability of section 2.7, with
   the stop threshold written in the PREREG. Cost against a single fixed look: 2.5-4.6% more maximum days for 5-20 looks,
   18-22% fewer expected days than the planned fixed test at the design effect, 37-43% fewer at 1.5 times it (section 2.2). On R551 at half effect the
   gain is 11 expected days of 262 and the power rises 0.614 to 0.634.
3. **Keep an extension option.** Spend 80% of alpha on the group-sequential plan and reserve 20% for an always-valid
   mixture that can run after the horizon. By the union bound the total stays at alpha. VERIFIED on R551's numbers:
   the final bar at 365 days rises from 2.02 to 2.11 (about 9% more days at the horizon than OBF at the full alpha); the measured false-pass rate
   is 0.026-0.028 to 1,200 days (nominal 0.0381); at half effect power at 365 days is 0.604 with 255 expected days
   (frozen: 0.614 and 262); at full effect 0.985 with 158 days (frozen 0.986 and 197, so 39 days saved); and the lane
   continues to a pass at half effect, 0.65 by 730 days and 0.74 by 1,095, instead of ending INCONCLUSIVE.
4. **The always-valid test alone** is the tool for a monitor (kill switch, large surprises) and for a lane whose
   effect is unknown by a factor of 2 or more. Against a correctly sized fixed test it costs 66-82% more days to reach
   80% power and leaves part of its alpha unspent (measured 0.018 of 0.0381 by day 365), and at half effect on R551 its
   power by 365 days is 0.41 against 0.61. At a large effect it is the fastest: median pass day 118 against 180 on R551
   at the full effect.
5. **Never:** a daily z >= 1.96 read (false-pass 0.25 over 500 daily looks, tested), a bar changed after a look, a
   pooled sleeve added after reading, a control with a mean estimated on the scored days, or a betting bound clipped
   to fit the data.
6. **Print in every PREREG:** the family-wise false-pass rate computed by `gs_stop_probs` (not the sum of the looks'
   alphas), the days to expected t = 2 at full and half effect, `compare_methods` rows for the planned rule, and what
   the lane would need (mean multiplier, K_eff, control-variate ρ) for 80% power at its final bar.

What is lost, in days, summarised: OBF with weekly looks about 2% more days at the horizon (final bar 2.02 against 2.0);
the 80/20 union about 9% on top of that; always-valid alone 66-82% for power 0.8 at the planned effect; Pocock about 20%.

## 6. Validation, runtime and limits

- **Tests:** `tests/test_evidence.py`, 53 tests, 30 s (`.venv/bin/python -m unittest tests.test_evidence`). All Monte
  Carlo tests use fixed seeds. Size tests allow alpha + 3 sqrt(α(1 − α)/n_paths). Examples: mixture boundary, 20,000
  null paths over 2,000 daily looks, size <= 0.025 + 0.0033 (measured about 0.017); betting capital, 4,000 null
  paths of two bounded distributions over 400 days; Gaussian mixture CS, 10,000 paths over 1,000 days; spent alpha
  per look against 400,000 simulated walks. The group-sequential integrator reproduces published bounds.
- **Mutation tests (the check fails on the broken rule):** 0.8 × the mixture boundary, z >= 1.96 daily, a betting bet
  that peeks at today's value, a CS at 40% of its radius, 1.96 at each of 5 looks, a control variate with a wrong
  mean, a prior twice too optimistic, and a 2.0 flat bar against the union rule.
- **Power curves** are monotone in the effect (common random numbers for the simulated rules; exact for integration);
  expected days are nonincreasing in the effect.
- **`python -m lab integrity`:** 0 errors (the same 14 warnings as before this work; 330 registry rows).
- **Reproduce the section 4 numbers:** `.venv/bin/python -m lab.evidence` prints false-pass rate, power, expected units
  and the days for 50% and 80% power for every design at full and half effect (about 5 minutes, 20,000 paths each,
  seed 0). `compare_methods` and `FROZEN_DESIGNS` carry the inputs.

**Limits, not hidden:**
- Boundaries on the z scale are exact for a Gaussian walk with known sigma. With a plug-in Newey-West sigma they are
  asymptotic, as the lab's own R512 notes (size 2.2-4.2% for a nominal 2.5%). The betting functions are exact for
  bounded data under the conditional null, not for the unconditional mean of an autocorrelated series.
- Every number in section 4 is a constant-effect, iid-normal model on one effect size. The frozen PREREGs use
  resampling or in-sample windows and agree where tested (section 3) and disagree for R278 A and C.
- The R551, R530, R463 and R390 effects are the PREREGs' in-sample figures (the lab's convention is half); the R551 sd
  is the long-run sd implied by the NW t. R278's sds are the PREREG's bp/day figures. No forward journal, sealed
  interim, data file, registry row or PREREG was read or changed.
- The pooled rows add a hypothetical equal-Sharpe sleeve. No real sleeve pairs with these lanes; real Sharpes and
  correlations decide the gain.
- Not built: multi-lane e-BH, a regime e-detector after a pass (open in the intake note), heavy-tail books (the intake
  note's open item), and a per-day look cost for NW-based sigma.

## Sources

- Ramdas, Grünwald, Vovk, Shafer (2023), game-theoretic statistics and safe anytime-valid inference, Statistical Science
  (arXiv 2210.01948); Grünwald, de Heide, Koolen (2024), safe testing, JRSS-B. Read by the lab on 2026-11-19
  (`research/intake/anytime_valid_20261119.md`).
- Waudby-Smith and Ramdas (2024), [Estimating means of bounded random variables by betting](https://arxiv.org/abs/2010.09686),
  JRSS-B 86(1): the predictable plug-in bets and hedged capital above.
- Howard, Ramdas, McAuliffe, Sekhon (2021), [Time-uniform, nonparametric, nonasymptotic confidence sequences](https://arxiv.org/abs/1810.08240),
  Annals of Statistics: the stitched bound in eq. (8) and the normal mixture; I read the v4 text on arXiv.
- Lan and DeMets (1983), [Discrete sequential boundaries for clinical trials](https://eclass.uoa.gr/modules/document/file.php/MATH301/PracticalSession3/Lan_DeMets_1983.pdf),
  Biometrika; Pocock (1977), O'Brien and Fleming (1979); the published three-look bounds were checked against
  [gsDesign's sfLDOF reference](https://keaven.github.io/gsDesign/reference/sfLDOF.html) and a boundary calculator's
  3.710 / 2.511 / 1.993. Content was rephrased for compliance with licensing restrictions.
- Wald (1945), sequential tests of statistical hypotheses (the SPRT and its expected sample size).
