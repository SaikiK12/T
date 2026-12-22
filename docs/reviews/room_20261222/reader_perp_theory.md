# Reader report: perpetual-futures pricing and the funding gap between a floorless and a clamped venue

Room 2026-12-22, reader `reader_perp_theory` (Haiku 5.5). Sources read in full: He, Manela, Ross, von Wachter,
"Fundamentals of Perpetual Futures", arXiv 2212.06888v7 (draft Sept 2026), and Ackerer, Hugonnier, Jermann,
"Perpetual Futures Pricing", arXiv 2310.11771v2 (Sept 2024). Page numbers are the printed page numbers at the foot of
each page. "PDF" is not used. Every step is tagged **[paper, eq. X]** (copied) or **[my derivation]**. Rates are per
8 hours unless stated. Annualised = x 1095 (3 x 365, HMRW App. B, p.64: "annualized by a factor of 3 x 365").

## 0. What the lab already holds (read, not repeated)
1. `carry.md`: HMRW eq. 7 (Binance), clamp binds 36-45% (Table B.1), cost band, rho = Phi - r, AHJ fair value as open rung j.
2. `room_20261208/reader_funding_formulas.md`: Kraken spec (rate = avg premium / n, no interest term), Hyperliquid F = P + clamp(r - P, +-0.05%), ADL, Deribit snippet.
3. `kraken_funding_check_20261208.md`: no pin at 1.25e-5/h on Kraken; Deribit zeros, no pin.
4. `reflection_20261125_decay.md` section 4: monthly Hyperliquid vs Kraken funding (Hyperliquid below floor Nov-Mar), decay checked on R508's window.
5. Named, not run: Q05 (`room_20261125b/open_questions.md:142`, formula check) and the AHJ residual kill test (`literature_edges_verified_20261207.md:165`). Not held: the identity G = D + spread, the pinned carry iota - r, the Kraken premium series (`kraken_funding_check_20261208.md:103`).

## 1. Pricing formulas (copied, with units and assumptions)

### 1a. HMRW (2212.06888v7)
- **Premium index and funding payment** [paper, Def. 1, p.13]: p_s = (F_s - S_s)/F_s (dimensionless). The funding payment
  per unit is Phi(p_s) F_s ds, "If Phi(p_s) is positive, the long pays the short." Phi is a rate per period.
- **Assumption 1** [p.14]: "The risk-free short rate r in the cash market is constant." r is the cash rate per period.
- **Assumption 2** [p.14]: 0 < R <= F/S <= R-bar < inf (bounded ratio). **Assumption 3** [p.14]: Phi weakly increasing,
  Phi^{-1}(r) a compact interval [x-, x+] with x+ < 1.
- **Equilibrium funding condition** [eq. 3, p.16]: "in equilibrium, the funding rate must equal the risk-free rate",
  i.e. Phi((F - S)/F) = r.
- **Price** [eq. 1, p.15; eq. 4, p.16]: F = (1 - Phi^{-1}(r))^{-1} S = lambda S (no costs, single venue, singleton level set).
- **Interval case** [eq. 6, p.18]: F in [(1 - inf Phi^{-1}(r))^{-1} S, (1 - sup Phi^{-1}(r))^{-1} S].
- **Binance funding rule** [eq. 7, p.19]: Phi(p) = kappa p + clamp(iota - kappa p, -gamma, gamma), with clamp(x,l,h) = min(max(x,l),h);
  kappa = 1 (dimensionless), gamma = 0.05% (clamp half-width), iota = 0.01% (interest component). Its proof [p.93]
  writes the branches: Phi(p) = kappa p + gamma if kappa p < iota - gamma; Phi = iota if |kappa p - iota| <= gamma;
  Phi = kappa p - gamma if kappa p > iota + gamma. Continuous, slope kappa outside the band, slope 0 inside.
- **Price under the clamp** [eq. 8, p.19]: F_t = kappa/(kappa + sgn(iota - r) gamma - r) S_t if r != iota; [eq. 9, p.19]:
  F in [kappa/(kappa + gamma - r) S, kappa/(kappa - gamma - r) S] if r = iota.
- **Round-trip cost bound** [eq. 10, p.20; eqs. 11-12, p.20]: with Phi^{-1}(r) = [x-, x+], lambda_L = (1-x-)^{-1},
  lambda_U = (1-x+)^{-1}: F in [lambda_L S - C, lambda_U S + C], C a round-trip cost (proportional).
- **Deviation** [eq. 17, p.27; text p.28]: rho = kappa p + sgn(iota - r) gamma - r (eq. 17). Text on p.28: "rho = kappa(F-S)/F
  + clamp(iota - kappa(F-S)/F, -gamma, gamma) - r = Phi - r". The two forms differ inside the band; the paper calls the
  first "greater tractability" (footnote 10, p.28).
- **Cost threshold** [eq. 18-19, p.28]: rho_threshold = (kappa + sgn(iota - r) gamma - r) c ~ kappa c, c = 2(c_S + c_F).
- **Trade payoff** [eq. 33, p.85]: P_t = u_0 - e^{-rt} u_t + int_0^t e^{-rs}(Phi(p_s) - r) F_s ds, with u = F - lambda S.
  **Restoring rate** [eq. 34, p.85]: a_t = (Phi(p_t) - r) F_t / u_t, "It is not an assumption that R_t itself has a mean-reverting drift."
- **Inside the clamp** [proof of Cor. 2, p.94]: "the funding flow inside the clamp is fixed as a fraction of notional rather
  than proportional to the deviation, so the restoring rate falls as the deviation becomes larger."
  Here a_t = (iota - r)(1 - x*)/(p_t - x*).
- **No-clamp benchmark** [eq. 15, p.22]: F = kappa/(kappa - r) S (AHJ), equal to eq. 8 without clamp.

### 1b. AHJ (2310.11771v2)
- **Premium and interest parts** [eqs. 4-5, p.7]: funding = kappa_t (f_t - x_t) + iota_t x_t, x = b/a exchange rate,
  kappa > 0 per period (dimensionless), iota the interest factor applied to x.
- **No-arbitrage cash flow** [eq. 6, p.7; text p.8]: E_t^{Qa}[(f_{t+1} - f_t) - kappa_t(f_t - x_t) - iota_t x_t] = 0.
- **Recursion** [p.8]: f_t = (1/(1+kappa_t)) E[f_{t+1}] + ((kappa_t - iota_t)/(1+kappa_t)) x_t.
- **Random maturity** [Thm. 1, eq. 10, p.9]: f_t = E_t^{Qa}[sum_{sigma>=t} prod (1+kappa)^{-1} (kappa_sigma - iota_sigma) x_sigma].
  With kappa constant and iota = 0: "theta is a geometrically distributed random variable with mean 1/kappa" [p.9].
- **Constant rates, discrete** [Prop. 1, eq. 12, p.10]: f_t = (kappa - iota)(1 + r_b)/(r_b - r_a + kappa(1 + r_b)) x_t,
  under (1+r_a)/(1+r_b) < 1 + kappa (eq. 11). "is increasing in r^a as well as decreasing in r^b and iota" [p.10].
- **Interest factor = rate differential** [Cor. 1, p.12]: iota_t = (r^a_t - r^b_t)/(1 + r^b_t) < kappa_t implies f_t = x_t.
- **Continuous, constant rates** [Prop. 3, p.19]: f_t = (kappa - iota)/(kappa + r_b - r_a) x_t, kappa + r_b - r_a > 0.
  [Cor. 3, p.19]: iota = r^a - r^b implies f = x.
- **Continuous random maturity** [Thm. 3, eq. 18, p.18-19; text p.19]: "tau is an exponentially distributed random time with mean 1/kappa."
- **Typo** [AHJ p.12]: "above the spot if delta > 0 ... and below the spot when delta > 0" (second should read delta < 0).

### 1c. Our two designs, in the notation above (my identification, assumptions marked)
- **Design K (Kraken linear PF_ perp)**: funding per hour = average premium / 8 [reader_funding_formulas section 1a, from the
  spec]. Per 8 hours this is Phi_K(p) = p, which is eq. 7 with gamma = 0 and iota = 0 (kappa = 1). Assumption: the
  premium is (mark - index)/index, not checked on the page.
- **Design H (Hyperliquid, Binance-type)**: eq. 7 with kappa = 1, gamma = 0.05%, iota = 0.01% per 8 hours. Hyperliquid pays
  hourly at one eighth of the 8-hour rate [reader_funding_formulas section 3a]; the per-8h identity is approximate.
- **Common cash rate r** (both legs funded at the same r, per 8h), assumed.

## 2. Bounds with trading costs and the size of deviations (numbers as printed)

- **Tiers** [Table 3, p.25]: round trip c = 2(c_S + c_F). Annualised rho thresholds (+-): Low 53.2%, Medium 114.3%,
  High 179.4% a year, i.e. per 8h: 0.0486%, 0.1044%, 0.1638%. Table 3 text: "The bounds become wider as the trading costs increase."
- **Deviation size by coin** [Table 4, p.30; the paper's rho is a fraction per year]:
  - mean rho, full sample: BTC 0.42, ETH 0.52, BNB 0.38, DOGE 0.50, ADA 0.51.
  - mean |rho|, full: 0.52, 0.63, 0.90, 0.86, 0.84.
  - mean rho before 2022: 0.69, 0.92, 0.69, 0.99, 0.99; after 2022: 0.17, 0.16, 0.11, 0.18, 0.09.
  - median rho after 2022: 0.08, 0.06, 0.07, 0.06, 0.03.
  - Inconsistency: intro says "The mean absolute deviation is about 52% to 90% per year" [p.3]; section 4.2 says
    "about 60% to 90%" [p.29]. The table supports 52%.
- **Comovement** [Table 5, p.31-32]: rho correlations 0.41-0.88 across coins; funding correlations 0.45-0.86.
- **Clamp share** [Table B.1, p.64]: clamp binds in 45.2% (BTC), 43.4% (ETH), 38.0% (BNB), 35.7% (DOGE), 36.5% (ADA) of hours;
  settlements at iota 41.7-50.4%. r < iota in 93% of hours [p.35].
- **Timing** [Table C.4, p.75]: basis half-lives 1.7-9.5 h; [Table D.2, p.81]: median holding 2 h at zero fees.

## 3. Derivation for our two designs (step by step)

**Step 1 (equilibrium, one venue, [paper, eq. 3-4, p.16]).** Phi(p*) = r gives F = S/(1 - p*) with p* = Phi^{-1}(r).

**Step 2 (Design K, [my derivation from eq. 7 with gamma = iota = 0]).** Phi_K(p) = p, so p_K* = r and F_K* = S/(1 - r).
Funding paid at equilibrium: r. Premium at equilibrium: r.

**Step 3 (Design H, r != iota, [paper, eq. 8, p.19] and [my derivation of p* from the branches of p.93]).**
If r < iota: p_H* = r - gamma, F_H* = S/(1 - r + gamma). If r > iota: p_H* = r + gamma, F_H* = S/(1 - r - gamma).
Funding at equilibrium: r.

**Step 4 (Design H, r = iota, [paper, eq. 9, p.19]).** Any premium in [iota - gamma, iota + gamma] is an equilibrium. The
price band is S/(1 + gamma - r) to S/(1 - gamma - r): width 2 gamma = 0.10% of S. Funding: iota = r.

**Step 5 (premium gap in equilibrium, [my derivation from steps 2-3]).** p_K* - p_H* = sgn(iota - r) gamma. With r < iota
(the paper's 93% of hours): p_K* - p_H* = +gamma = +0.05% per 8h = +54.75% a year. The price gap F_K*/F_H* - 1 =
gamma/(1 - r) ~ +gamma: the Kraken perp is ~0.05% above the Hyperliquid perp when both sit at their no-arbitrage
points. This is not a no-arbitrage constraint across venues (the paper treats venues as segmented, p.12).

**Step 6 (funding gap in equilibrium, [my derivation]).** Trader long K, short H receives G = F_H - F_K per 8h.
Equilibrium: F_H = F_K = r, so G = 0. **In equilibrium the design gap pays nothing in funding; its premium spread is a price effect.**

**Step 7 (identity out of equilibrium, [my derivation from steps 2 and 6 and the paper's Phi = kappa p + clamp(...)]).**
Let D_H(p) = clamp(iota - p, -gamma, gamma) = Phi_H(p) - p (exact for kappa = 1). Then
  G = Phi_H(p_H) - p_K = D_H(p_H) + (p_H - p_K).
Two consequences:
- (7a) Pinned hours (|p_H - iota| <= gamma): Hyperliquid pays iota, so G = iota - F_K exactly, with F_K the Kraken funding per 8 hours.
- (7b) Bound: |G| <= gamma + |p_H - p_K|, i.e. |G| <= 54.75% a year + the premium spread (a year x 1095).

**Step 8 (in terms of rho, [paper, p.28: rho = Phi - r] and [my derivation]).** rho_K = p_K - r, rho_H = Phi_H(p_H) - r, so
  G = rho_H - rho_K (the cash rate cancels because both legs fund at r).
Within each venue's cost band, |rho_v| <= c_v (eq. 19, p.28), so |G| <= c_H + c_K. At the High tier, c = 0.1638% per 8h,
the bound is 0.3276% per 8h = 358.8% a year. This is a loose bound for a funding gap, not a trading bound.

**Step 9 (pinned state with r < iota, [my derivation from step 8]).** When Hyperliquid is pinned, rho_H = iota - r > 0.
A short-Hyperliquid, long-spot convergence earns rho_H per period, so the pinned carry over cash is (iota - r) per 8h,
i.e. (iota - r) x 1095 a year. With r = 0.005% per 8h this is 5.5% a year, whatever the coin's premium inside the band,
since D_H is constant there. The restoring rate inside the band is not proportional to the deviation [paper, p.94].

**Stated assumptions for steps 1-9:** same spot and same cash rate for both venues; kappa = 1 per 8 hours on both;
the Kraken premium is (mark - index)/index; the Hyperliquid clamp applies to the per-8h average premium; no
cross-venue cost beyond the two venues' own cost bands; no cap binds (Kraken 0.5%/h; Hyperliquid 0.5%/h).

## 4. Testable predictions for the funding gap (at most eight)

Units: G in % per 8 h (x 1095 for % a year). Data: hourly funding for both venues (`data/hyperliquid/funding`,
`data/kraken_hist/raw` are held); the Kraken premium, mark and index hourly series are not held; a cash-rate series
(`data/macro`, Aave or T-bill, as in carry.md rung j). Lab search: `scripts/seen_rounds.py --pages` on the phrases
"clamp", "interest component", "clamp binds", "premium spread", "funding gap", "half-life", "random-maturity",
"Hyperliquid funding", "Kraken funding" (run 2026-12-22).

**P1. Pinned-hour identity (sign and size).** In hours when Hyperliquid's funding equals iota exactly, G = iota - F_K.
Sign: G > 0 iff Kraken pays less than 0.01% per 8h. Size: |G| <= gamma + |spread| = 54.75% a year + spread.
Depends on the coin's premium only through Kraken's funding. Refuted if, in pinned hours, G differs from iota - F_K
beyond timestamp alignment, or if Hyperliquid funding differs from iota in an hour it should pin.
Lab status: identity, not written as such; Q05 (PARTLY) tests the formula, not the identity. Not tested.

**P2. Size bound with premium spread.** |G| <= 54.75% a year + |p_H - p_K| (x1095), and |G| <= c_H + c_K when both venues
sit inside their bands. Refuted by any matched hour with |G| above that bound (with the bound computed from the same
hour's premia). Lab status: not found in seen_rounds output.

**P3. Equilibrium premium spread with zero funding gap.** When the cash rate is below iota (r < 0.01% per 8h), over a
long window in which both venues are arbitraged (post-2022 in the paper's sample): E[G] ~ 0 and E[p_K - p_H] ~ +gamma
(= +54.75% a year, the D_H identity of step 7). Refuted if the mean premium spread is ~0 while E[G] ~ 0, or if E[G] is
significantly non-zero with r < iota. Lab status: not found ("premium spread" 0 hits). Needs the Kraken premium series.

**P4. Pinned carry is the cash-rate gap, not the premium.** When Hyperliquid pins, E[F_H - r] = iota - r, i.e. (iota - r) x 1095
a year: 5.5% a year at r = 0.005% per 8h, 0% at r = iota. Independent of the premium level inside the band and of
volatility. Refuted if the pinned excess over cash differs from iota - r, or varies with the premium inside the band.
Lab status: partly. `scout_rates.md` found Hyperliquid BTC funding exactly at 0.0000125 per hour (10.95% a year) and the
Boros mid not pinned (4.5% of hours); the carry dossier's rung b and c hold funding-gap books, but not this identity.

**P5. Pin share falls as the cash rate departs from iota.** The share of Hyperliquid settlements at iota is 36-50% when
|r - iota| is small (the paper's Binance analogue, Table B.1, p.64), and falls as |r - iota| grows, because the pinned
carry (iota - r) attracts arbitrage that moves the premium out of the band (step 9; my derivation, untested). Refuted if
the pin share is >= 50% when |r - iota| > 0.005% per 8h (about 5.5% a year), or <= 15% at r = iota. Lab status: Q05 PARTLY (formula, not share).

**P6. Pull inside the band is weaker than outside.** Outside the band the premium's pull is kappa = 1 per 8h (step 2,
Phi slope 1; AHJ mean horizon 1/kappa = 8 hours [AHJ p.9]). Inside the band it is (iota - r)(1 - x*)/(p - x*)
[paper, p.94], which does not grow with the deviation. The 8-hour-ahead change in Hyperliquid's premium should regress on
its deviation with a slope near 0.5 (AHJ, 1/(1+kappa)) outside the band and clearly smaller inside. Sign: negative
slope; size: half-life 8 hours outside, longer inside. Refuted if the slope inside equals the slope outside.
Lab status: not tested (`half-life` hits concern carry VECMs and Kraken spells, not this regime split).

**P7. Decay and an asymmetry.** The paper's trend on |rho| is -0.22 a year [Table 10, p.48]; the post-2022 mean falls to
0.09-0.18 from 0.69-0.99 [Table 4, p.30]. Prediction for |G|: a negative trend of about 20 points a year over 2025-26 as
capital enters. Second part: deviations with rho < 0 (perp below spot, reverse trade needs borrowed spot) persist longer
on alts than rho > 0, because the paper says shorting infrastructure was "underdeveloped" early on [p.36]. Refuted if |G|
has no trend, or if negative-side deviations close as fast as positive ones. Lab status: partly. The reflection's monthly
table (Hyperliquid below floor Nov-Mar, -7 to -15%/yr) shows the sign flip; the decay verdict is in
`reflection_20261125_decay.md` section 4, not re-checked here.

**P8. Volatility lowers the gap.** Trailing 120-day spot volatility enters |rho| negatively: coefficient -0.02 (t -4.5)
[Table 10, p.47], -0.007 to -0.023 on the HAR-RV forecast [Table D.3, p.81]. Prediction: |G| falls with trailing volatility,
which is opposite to a Value-at-Risk tightening of arbitrage. Refuted by a positive coefficient of |G| on volatility in a
regression with the same controls. Lab status: not found in seen_rounds output.

## 5. What the papers say about the decay of deviations

- **Level decay (years, capital and competition).** "Deviations decline on average about 22 percentage points a year,
  consistent with an increase in arbitrage capital and competition among arbitrageurs (Kondor, 2009)" [p.3]. The
  trend coefficient is -0.22 on |rho| [Table 10, p.47-48]: "implies an average decline in the annualized absolute
  deviation of approximately 22 percentage points per year." After 2022: "the average deviation reduces by almost 80%"
  [p.29]. "futures-spot spreads become much closer and anchored to 0 ... The market is becoming increasingly efficient" [p.33].
- **Capital shock (portfolio margin, 20 Apr 2022).** Table 11 [p.50]: change in |rho-bar| of -3.3 to -7.8 points over
  windows of 20-90 days (HAC t -1.7 to -4.1). Read as the capital-to-deviation elasticity from one event, not a half-life.
- **Liquidity and spreads.** The effective spread falls 48-73% after 2022 for BTC, ETH, BNB, DOGE [p.42].
- **Mix of the return.** Price convergence "plays a dominant role ... while funding rate payments have a more minor role,
  which seems to diminish over time" [p.39]. In 2024 funding is most of the BTC return (18.15 of 21.44).
- **Reversion (hours, mechanics).** Basis half-life 1.7-9.5 hours [Table C.4, p.75]; median holding time 2 hours at zero
  fees [Table D.2, p.81]; AHJ's random horizon has mean 1/kappa = 8 hours at kappa = 1 per 8 hours [AHJ p.9, p.19].
  Two clocks: the level decays over years through capital; the reversion runs over hours through funding.
- **Not in the papers.** No per-coin calendar half-life, and no decay law for a clamped venue inside its band. The
  paper's sample ends 2024-03-11 (Table 2, p.24). Caveat [p.18]: the rate moves needed to rationalise the deviations are
  "one to two orders of magnitude larger than observed movements in financing rates."

## 6. Errors and gaps found in the sources (for the critic)
- HMRW p.3 vs p.29: 52-90% vs 60-90% mean |rho|; Table 4 supports 0.52 (BTC). Eq. 17 (sgn form) and the p.28 text (clamp form) differ inside the band.
- HMRW Table 10 columns are unlabelled; I took the text's |rho| trend of -0.22 (p.48).
- AHJ p.12 typo: "delta > 0" twice.
- HMRW's numbers are in-sample for 2020-01 to 2024-03 (Table 2, p.24); the v7 draft is dated Sept 2026 but reports no 2025-26 data.

## 7. Summary (12 lines)
1. HMRW: Binance/Hyperliquid funding is Phi(p) = p + clamp(iota - p, +-gamma) (eq. 7, p.19); no-arb F = kappa/(kappa + sgn(iota - r)gamma - r) S (eq. 8).
2. AHJ: f = (kappa - iota)/(kappa + r_b - r_a) x (Prop. 3, p.19); f = E[x at an exponential time, mean 1/kappa] (p.19).
3. No-arb on the clamped venue: equilibrium premium is r - sgn(iota - r) gamma (my step 3); on Kraken it is r (step 2).
4. Equilibrium: both funding rates equal r, so the funding gap G = 0; the premium spread p_K - p_H = +gamma when r < iota (step 5-6).
5. Identity (step 7): G = clamp(iota - p_H, +-gamma) + (p_H - p_K); pinned: G = iota - F_K; |G| <= 54.75% a year + premium spread.
6. Costs: rho in each venue's band (+-c, Table 3: 179.4% a year at High); |G| <= c_H + c_K (step 8).
7. Pinned carry over cash is (iota - r) per 8h (5.5% a year at r = 0.005%/8h), independent of premium inside the band (step 9, P4).
8. Numbers (paper): mean |rho| 52-90% a year; post-2022 mean rho 0.09-0.18 a year; 36-45% of hours clamp binds; trend -22 points a year.
9. Eight predictions (P1-P8): identity, bound, equilibrium premium spread, pinned carry, pin share, weaker pull inside band, decay with asymmetry, volatility sign.
10. Lab status: none tested exactly; Q05 (formula) and scout_rates (exact Hyperliquid floor) are the nearest; the Kraken premium series is not held.
11. Decay: two clocks (level over years via capital; reversion over hours via funding); no decay law for a clamped venue inside its band in the paper.
12. Most fragile link: the Kraken premium definition and the Hyperliquid per-8h aggregation (both assumed), so P3 needs the premium data before any money rule.
