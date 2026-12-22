# Reader report: no-trade bands and thresholds under costs (Martin & Schöneborn; Lipton & López de Prado)

Page numbers are the printed page numbers of each paper. "PDF p." means I read the PDF page itself.
Units: bp = basis point. Our state s is a funding rate in bp/day. Cost C is in bp of notional.

## 0. What the lab already has (seen_rounds.py)
- `--pages "threshold"`: 15 files hit. Top rows: docs/LESSONS.md (9), docs/reviews/room_20261202/audit_carry_tests.md (9), docs/reviews/room_20261202/reader_carry_field.md (8), docs/methods/carry.md (6), docs/archive/HYBRID_REVIEW_20261029.md (4).
- Also hit: docs/reviews/room_20261125/matrix_closed_market.md, room_20261125b/critic_greeks.md, room_20261126/critic_r531_book.md, room_20261201/miss_fail_2.md, room_20261203/critic_r542_prereg.md and reader_kraken_mark.md, docs/REELS_TRANSCRIPT.md, docs/archive/ADAPTIVE_SELECTION_AND_DRIFT.md, room_20261125/critic.md and matrix_margin_liquidation.md.
- `--pages "transaction cost"`: no hits at all.
- I did not open these pages, so I cannot say what they conclude about bands. The carry method dossier (docs/methods/carry.md) is the one to read first before any test.

## 1. Paper A: Martin & Schöneborn, "Mean Reversion Pays, but Costs" (arXiv 1103.4934; Risk 24(2), 2011)

### 1.1 Model
- State: dX_t = µ(X_t) dt + σ(X_t) dW_t (eq. 1, p.4). X is the price of a synthetic instrument, in money per lot. µ is money per day, σ is money per √day.
- Position θ_t (lots) = g(X_t) in the frictionless case. There is no risk-free rate in the drift (p.3, "there will be no risk-free rate in the drift").
- P&L comes from the change in the state: θ_s dX_s (p.4, footnote 4: "θ_s (X_{s+ds} − X_s)").
- Objective (p.4, eq. after "Define the value function"): V_t = ∫_t^∞ e^{−r(s−t)} E[U(θ_s dX_s)] ds. It is discounted expected CARA utility of incremental P&L, with U(0)=0, U'(0)=1, U''(0)=−1/G (p.4). G is risk appetite in money units (p.4, "has units of money").
- Incremental utility rate (p.5, eq. after eq. 2): U̇(x,θ) = µ(x)θ − σ(x)²θ²/(2G). This is a mean-variance penalty on the position.
- Frictionless optimum (p.5, eq. 3): θ̂ = (µ(X)/σ(X)²)·G, "expected return ÷ variance, × gearing factor".
- Rebalancing gamma (p.5, eq. 4): ĝ0'(X) = [µ'(X) − 2µ(X)σ'(X)/σ(X)] G / σ(X)².
- Generator (p.5, eq. 5): L[f] = µ f' + ½σ² f''. HJB form (p.5, eq. 6): (−r + L) f = −U̇(X, g(X)).
- Trading costs (p.7, eq. 10): in a DT zone the value drops by ε₋|θ♯ − θ| when buying-side target θ♯ ≤ θ, and by ε₊|θ♯ − θ| when θ♯ ≥ θ. ε± are "the costs of buying and selling one lot", in monetary units, "TCMs" (p.7, lines "The parameters ε+, ε− , which have monetary units").
- Shape: DT-NT-DT (Figure 1, p.2). In the NT zone X ∈ [h₋(θ), h₊(θ)] no trade happens. Outside it, trade instantly to the nearer boundary.
- Optimal boundary: coupled nonlinear equations (15) and (16) (p.8–9), with C±, I and D defined on p.6–7. Not closed form, but computable.
- Small-cost symmetric cost: ε = ½(ε₊ + ε₋) (p.9, "buying and selling costs only ever occur as their sum").

### 1.2 Trading boundaries and no-trade band
- Horizontal half-width (p.9, eq. 17; PDF p.9 checked): ½(ĥ₊(θ) − ĥ₋(θ)) ~ (3εG / (2|ĝ0'(x)|))^{1/3}.
- Vertical half-width (p.9, eq. 18; PDF p.9 checked): ½(ĝ₊(x) − ĝ₋(x)) ~ (3εG|ĝ0'(x)|² / 2)^{1/3}. This is eq. 17 times |ĝ0'|.
- Midpoint displacement, horizontal (p.9, eq. 19; PDF p.10 checked): ½(ĥ₊ + ĥ₋) − ĥ0 ~ −θ (2ε² / (3|ĝ0'(x)|² G))^{1/3}.
- Midpoint displacement, vertical (p.10, eq. 20; PDF p.10 checked): ½(ĝ₊ + ĝ₋) − ĝ0 ~ −θ (2ε²|ĝ0'(x)| / (3G))^{1/3}.
- Next terms: O(ε), O(ε^{5/3}) (p.9, "the next terms in the expansions are O(ε), O(ε^{5/3})").
- OU case (p.10, eq. 21; PDF p.10 checked), with dX = (a − bX)dt + σdW (p.10): horizontal half-width (3σ²ε / (2b))^{1/3}; vertical half-width G(3b²ε / (2σ⁴))^{1/3}.
- OU approximate boundary (p.11): θ±/G = [(a − bX)/σ²] (1 − (2bε/(3σ²))^{2/3}) ± …, the sign and form are partly lost in extraction. Read it from PDF p.11 before use.
- Cost scaling of value (p.10): "the full dependence is ∝ ε^{2/3}" (p.10, lines 455–457).

### 1.3 The cube-root law, quoted
- p.2, lines 71–74: "Intriguingly, both sources of problem produce the same conclusion to the extent that the width of the NT region is, for small transaction costs, proportional to the cube root of the cost of trading one lot of the underlying asset."
- p.9, lines 416–417: "The first is the one-third power law dependence on transaction cost."
- p.13, lines 606–608 (Conclusions): "In common with the Merton problem we find that the optimal NT zone width is proportional to the cube root of the transaction cost."

### 1.4 Limits
- Small ε: first-order expansion in ε^{1/3}; the paper says the small-cost approximation is valid when the band is small (p.9–10). The paper gives no explicit error bound.
- Perpetual, diffusion, Markov, no jumps; the paper says a non-Markovian strategy is not excluded (footnote 3, p.3).
- Continuous rebalancing: the trade moves θ to the boundary. Trades are partial and instantaneous.
- Discounting: r does not enter eq. 17–21. The paper says "(in fact the latter does not even feature in the approximation, and it seems to have very little effect in practice)" (p.11, lines 554–555).
- b → 0 degenerate: the horizontal width → ∞, vertical → 0, and the O(ε) term matters (p.11, lines 567–573).
- Their numerical checks (p.11, Fig 2): with σ = 1, b = 0.5 (so stationary sd = 1), the half-width is 0.45 for ε = 0.03 and 0.90 for ε = 0.24 (by eq. 21, my arithmetic). The paper calls the fit "good" for both (p.11, lines 563–565). So their tested range has half-width / stationary sd ≈ 0.45–0.90.
- Their extended model (eq. 22) has a singularity for ν > 1/4 (the extraction reads "ν exceeds 14", p.13, line 613). I did not check the number on the PDF.

## 2. Paper B: Lipton & López de Prado, "A closed-form solution for optimal mean-reverting trading strategies" (arXiv 2003.10502)

### 2.1 Model
- Discrete OU (sec. 3, p.3; PDF p.3 checked): P_{i,t} − E0[P] = κ(E0[P] − P_{i,t−1}) + σε_{i,t}, ε ~ N(0,1). See the errors list, item E1.
- Continuous OU in scaled units (sec. 4, p.3; PDF p.3 checked): dx' = κ'(θ' − x')dt' + σ'dW', x'(0)=0 (eq. 1). Scaling t = κ't', x = √(κ'/σ'²)x', and so on. Scaled: dx = (θ − x)dt + dW, steady-state mean θ, sd Ω = 1/√2.
- Trade: long when θ ≥ 0. The rule is a stop-loss π (<0) and a take-profit π̄ (>0), in x-units relative to entry (x(0)=0). Exit at the first hit of π̄, π, or at time T (p.3, PDF p.3).
- Objective (p.3, eq. after the stopping-time definition): SR = E{x_ι/ι} / √(E{x_ι²/ι²} − (E{x_ι/ι})²), with ι = inf{t : x_t = π or x_t = π̄ or t = T}. Also DUR = E{ι}. This is a per-trade mean of the rate x/ι, divided by its dispersion across trades. It is not annualised.
- P&L is the change in the state from entry (x_ι). It is not an income from holding.
- Costs: none in the SR (sec. 8.5 adds them in a different way, see below).

### 2.2 Formulas that give boundaries
- Scaled Υ = (1 − e^{−2T})/2 (p.3, eq. after the SR); check: T = 1.96 gives Υ = 0.490, T = 4.26 gives Υ = 0.4999, T = 6.56 gives Υ = 0.499999. These match the text on p.9 (line 637).
- Optimal bounds are found numerically, by maximising the SR of eq. (2) over (π, π̄) (p.9–10). The "closed form" is the heat-potential system (3)–(8), solved by Volterra integration. Its symbols are partly lost in extraction; I did not check (3)–(8) on the PDF.
- Table 1 (p.20): θ = 1, π* = −4.0 and π̄* = +4.0 at all three T; the values are SR = 1.2261, 1.3824, 1.3709 at the three T. For θ = 0.5: π̄* = 0.6, 0.9, 1.0. For θ = 0: π̄* = 0.1, 0.4, 0.1.
- Expected duration with no bounds (sec. 8.2, p.10–11, eq. 13–18): (θ−x)g' + ½g'' = −1, with g(π)=g(π̄)=0. Solution (eq. 17): g^{(1)}(x; π, π̄) = 2[(G(π̄−θ) − G(π−θ)) / (I(π̄−θ) − I(π−θ))] (I(x−θ) − I(π−θ)) − (G(x−θ) − G(π−θ))] with G and I defined on p.10. This is the Feynman–Kac ODE for expected exit time. The idea is what matters for us, see section 3.
- Perpetual (sec. 8.4, p.13, eq. 20): V'' − 2xV' − λV = 0, λ = 2r/κ, V(l)=l, V(u)=u, V'(u)=1. Optimal u solves eq. (23), by Newton on Kummer functions M.
- Bertram renewal result (sec. 8.3, p.12–13): ε(l→u) = 2(G(u) − G(l)), and round-trip mean ε(l→u→l) = 2√π (I(u) − I(l)). Their footnote 1 says Bertram's notation is dimensionally incorrect.
- Linear costs, de Lataillade et al. (sec. 8.5, p.16, eq. 26–27): Fredholm equation g(x) − ∫_{−q}^{q} K(x,y)g(y)dy = f(x), matching g(q) = Γ. No trade for −q < x < q. Their own example (Γ = 0.1, Δ = 1) has critical q = 0.0561 and q = 1.0131. For a costed band, this is the closest formula to ours in the pair, because the cost enters at the boundary.

### 2.3 Limits
- Perpetual or finite T, diffusion with constant coefficients, no jumps in the main results. Jumps (sec. 8.4, p.15) need a shooting method.
- The SR uses per-trade rates and no discounting in sec. 4–7. Sec. 8.4 adds a discount rate λ.
- Stop-loss and take-profit levels are fixed in x-units relative to the entry, i.e. they are exits on price change.
- Sec. 8.5 costs are added only to the stopping problem, by a fixed matching, not by an optimisation over costs in the SR.

## 3. Which formulas apply to OUR case (pair income, flat or long, K = 20 slots)

Our P&L per day while holding is θ_t · s_t dt, with θ ∈ {0, 1}. Neither paper has that P&L.

1. Martin's P&L is θ dX, a change in the state. Ours is θ s dt, a level of the state. A level-income is not an increment, so Martin's U̇ = µθ − σ²θ²/(2G) does not hold for us. If I set X = cumulative funding, dX = s dt, then µ_X = s, which is a second state variable and not mean-reverting. The paper's 1D model then does not cover it. Also σ_X = 0 and eq. 4 and eq. 17 blow up (ĝ0' ∝ 1/σ²). So the formula does not transfer under that mapping.
2. The mean-reverting part of Martin is in the drift µ(X), and the state X is the price. In ours, the mean-reverting object is s itself, and s is the reward rate. So the level of s carries both the reward and the mean reversion. This is a case the paper does not cover.
3. The cube-root law comes from continuous, partial rebalancing of θ (each small move pays ε|dθ|). Our trade is a full 0 → 1 → 0 switch, paid once per round trip. There is no DT-NT-DT band in θ. The problem is an optimal-stopping problem with two thresholds (enter at b, exit at a), not a singular control with a buffer. So the cube-root scaling does NOT transfer.
4. Cost units: ε in Martin is the cost of trading one lot, in the same units as X (money per lot). Our C is bp of notional, one-off per round trip. ε = C/2 (per side), as Martin defines ε = ½(ε₊+ε₋). That part maps. But the comparison with the state's sd needs both in the same units, and ours are bp of notional versus bp/day. That comparison is meaningful only with a holding horizon.
5. Objective: Martin maximises discounted CARA utility of P&L, with a mean-variance term (G). Ours is long-run average net return, with no variance term and no discounting. Martin's reduction needs G finite (the variance penalty). As G → ∞, θ̂ → ∞ and the paper does not reduce to ours.
6. Hurdle h = 1.13 bp/day is the cash return (the CLAUDE.md figure for cash, 1.13 bp a day). The analogue in the papers is the opportunity cost c (LdP eq. 24, λ = 2c/κ; sec. 8.4, p.14). Using c as the drift penalty in a holding value is a mapping I have not checked.
7. What might transfer, as a derivation I have not run: LdP sec. 8.2 (Feynman–Kac for expected exit time, eq. 13). With our state s and reward rate s, the expected income from holding until s first hits a is u(s), solving κ(µ − s)u' + ½σ²u'' = −s, with u(a) = 0. Entry is an optimal-stopping choice between u(s) − C and the flat value. This is an assumption on my part (the ODE is the standard Feynman–Kac for accumulated reward, not in either paper). It needs a numeric check before use.
8. Summary of transfer: Martin's cube-root formula does NOT apply. LdP's exit-time and cost-matching machinery can be re-derived for a reward equal to the state. Neither paper gives our thresholds.

## 4. Worked example (by hand, bp/day)

Inputs: innovation sd σ_inn = 3 bp/day; daily autocorrelation ρ = 0.9; round-trip cost C = 40 bp, so ε = C/2 = 20 bp (Martin's definition, one side); hurdle h = 1.13 bp/day.

Step 1, stationary sd: Var = σ_inn²/(1 − ρ²) = 9/0.19 = 47.37 (bp/day)², sd = 6.88 bp/day.

Step 2, equivalent OU rate and diffusion (exact AR(1) to OU mapping at Δt = 1 day): b = −ln ρ = 0.10536 per day. σ_OU² = 2b · Var = 0.21072 · 47.37 = 9.98 (bp²/day). The innovation gives σ_inn² = 9; the 9.98 includes the continuous-time correction. (Units: σ_OU in bp/√day.)

Step 3, the user's formula, as written: w_user = (3σ²C/4)^{1/3} = (3 · 9 · 40 / 4)^{1/3} = 270^{1/3} = 6.46 bp/day.
- Dimension check: σ² is (bp/day)² and C is bp, so 3σ²C/4 is bp³/day². Its cube root is bp/day^{2/3}, not bp/day. The formula is dimensionally inconsistent.
- It equals Martin's eq. 21 with ε = C/2 and b set to 1 per day: 3σ²ε/(2b) = 3·9·20/2 = 270. So the user's formula drops the 1/b factor, equivalent to b = 1/day.
- Thresholds from it: b_entry = h + w = 1.13 + 6.46 = 7.59 bp/day; a_exit = h − w = 1.13 − 6.46 = −5.33 bp/day.

Step 4, Martin's eq. 21 with the consistent OU inputs (horizontal half-width, in state units): w_M = (3σ_OU² ε / (2b))^{1/3} = (3 · 9.98 · 20 / 0.21072)^{1/3} = (2842)^{1/3} = 14.16 bp/day. Check: (3 · Var · ε)^{1/3} = (3 · 47.37 · 20)^{1/3} = 14.16.
- Thresholds from it: b_entry = 1.13 + 14.16 = 15.29; a_exit = 1.13 − 14.16 = −13.03 bp/day.
- Note: this gives a band centred at h, which is the user's choice of centre, not the paper's. Martin's band is centred on the no-cost optimum ĥ0 plus a displacement (eq. 19). For us the centre is unknown. Assumed.

Step 5, validity of the small-cost approximation. Martin's expansion parameter, from eq. 17 and eq. 21: half-width / stationary sd = (3ε / sd)^{1/3}. Check: cheap case, (3·0.03/1)^{1/3} = 0.45; expensive, (3·0.24/1)^{1/3} = 0.90 (paper's own cases, σ_stat = 1, p.11).
- Our case: 3ε / sd = 3 · 20 / 6.88 = 8.72, so the ratio is (8.72)^{1/3} = 2.06 (paper-consistent w, 14.16 / 6.88).
- User's w = 6.46 gives ratio 6.46 / 6.88 = 0.94, which matches the paper's tested expensive case, but it is still not small.
- So: the small-cost approximation is NOT valid here on the paper's own terms. The band is 2 stationary sd wide (paper-consistent), and the paper tests only up to about 0.9 sd. Plus the dimensional issue in step 3 and the mapping issues in section 3. Do not use the band as a threshold without a numerical solution.

Step 6, what the numbers would need: a numeric check of the stopping problem in section 3, item 7, over a grid of (b, a) on a simulated AR(1) of s with ρ = 0.9 and C = 40 bp round trip, with the hurdle 1.13 bp/day as opportunity cost. Result to report: net bp/day, and the share of the net from the top month.

## 5. Errors and typos I suspect

Lipton & López de Prado (2003.10502):
- E1. Sec. 3, p.3 (PDF p.3 checked): "P_{i,t} − E0[P_{i,T_i}] = κ(E0[P_{i,T_i}] − P_{i,t−1}) + σε". Under the SDE of sec. 4 (eq. 1: dx = κ(θ−x)dt + σdW), the discrete form is P_t − m = (1−κ)(P_{t−1} − m) + noise, i.e. the deviation shrinks with a positive coefficient. The printed equation gives coefficient −κ on the deviation, which flips sign. So the OLS κ̂ of sec. 3 estimates a sign-flipped quantity. I could not confirm which is intended. Likely a typo. Treat sec. 3 as unverified.
- E2. Table 1 header (p.20): columns are labelled "0.49, 0.8", "0.4999, 1.96", "0.499999, 4.26". The text (p.9, line 637, and Fig 3 caption) gives Υ = 0.49, 0.4999, 0.499999 with T = 1.96, 4.26, 6.56, and Υ = (1 − e^{−2T})/2 confirms 0.49 ↔ 1.96. So the table columns are misaligned: 0.8 should be 1.96, and so on. Also 0.8 gives Υ = 0.40, not 0.49.
- E3. Table 1, θ = 1: π* = −4.0 and π̄* = 4.0 at all T. These are the edges of the search grid, so they are boundary solutions, not interior optima. The text (p.9, lines 650–651) reads the same result as "not optimal to stop the trade early". The grid-edge reading should be stated.
- E4. Sec. 3 and sec. 8.2: the symbols π̄ and π lose their bars in extraction (p.2–3, lines 104–108). Both use π for stop and take-profit in the extraction, which is ambiguous. Read PDF p.2 before use.
- E5. Sec. 8.5 (p.16): "The trader should not change her position when −q < x < q" uses "q" for a boundary in one place and the matching "g(q) = Γ" in another. Consistent, but the closed form is only for the matching condition, not for the SR.
- E6. p.16, line 1089: "strong misprising" (typo). Trivial.
- E7. The SR of eq. (2) is per trade, not per year. The paper calls it "the Sharpe ratio" (p.3, line 188). Not an error, but do not compare with annualised Sharpe numbers.

Martin & Schöneborn (1103.4934):
- M1. p.13, line 613: "when ... the parameter ν exceeds 14" (extraction). The singular point X = ±1/(c√(4ν−1)) needs ν > 1/4, so "14" is probably "1/4" with the fraction lost. Check on PDF p.13.
- M2. The arXiv header says "November 26, 2024" (p.1). That is the compile date of the file, not the paper's date. Not an error of content.
- M3. Eq. 11 of the OU approximation (p.11, lines 542–547) is partly garbled in extraction (θ±/G = (a−bX)/σ²(1 − …) ± …). Read PDF p.11 before use.
- M4. Their footnote 6 (p.10) cites Shreve & Soner for the cube-root law of the Merton problem. Not checked against Shreve & Soner.
- M5. p.9, line 416: "one-third power law" is the paper's own phrase and is correct for eq. 17–18.

## 6. What I could not read
- Martin p.11 approximate boundary formula (extraction garbled); not checked on PDF p.11.
- Martin p.12–17 (appendix formulas for C±, D±, Wronskians): read as text only. Not checked on PDF.
- Lipton & López de Prado eq. (3)–(8) (heat-potential Volterra system): symbols partly lost. Not checked on PDF.
- Lipton & López de Prado figures (1–12) are images. Not viewed. Table 1 read from the text layer, not the image.
- The other band papers in the folder (1203.5957, 2212.06888, 2310.11771) were not part of this task and were not read.
- The seen-before pages (section 0) were not opened.

## 7. Summary (10 lines)
1. Martin & Schöneborn: cube-root band, eq. 17–21, valid for continuous partial rebalancing of a diffusion with a mean-variance utility. Not our 0/1 pair switch.
2. Lipton & López de Prado: exit thresholds by heat potentials for SR of a price-change P&L. Their P&L is a price change, not an income.
3. Neither paper's P&L is a level of a mean-reverting state, which is our case (income s dt while holding). The mapping fails.
4. The user's formula (3σ²C/4)^{1/3} = 6.46 bp/day is dimensionally inconsistent: it is Martin's eq. 21 with b set to 1/day.
5. Martin's eq. 21 with consistent OU inputs (b = 0.105/day, σ_OU² = 9.98) gives a half-width of 14.16 bp/day, against a stationary sd of 6.88 bp/day.
6. Thresholds from the two versions: entry 7.59 / exit −5.33 (user) or 15.29 / −13.03 (consistent), both centred on h = 1.13.
7. Small-cost validity: ratio (3ε/sd)^{1/3} is 2.06 (consistent) or 0.94 (user). The paper tests only up to about 0.9. Not valid here.
8. Suspected typos: LdP sec. 3 sign (E1), LdP Table 1 Υ/T headers (E2), LdP grid-edge optima (E3), Martin ν = 14 (M1).
9. Usable idea, not yet run: Feynman–Kac expected income u(s) with reward equal to the state, with entry as optimal stopping against C and the 1.13 bp/day hurdle (section 3, item 7).
10. Do not use any band from these papers as a live threshold. Run the numeric stopping problem first and report net bp/day and the top-month share.
