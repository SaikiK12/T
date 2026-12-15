# Reader report: drawdown-constrained stake sizing (Grossman-Zhou 1993, Cvitanic-Karatzas 1995, Chekhlov-Uryasev-Zabarankin 2005)

Room 2026-12-03, reader "drawdown". Written by a Haiku reader. Page numbers are PDF page indices of the file read. Quotes are copied from the extracted text (pdftotext) or from a rendered page image where a formula had to be checked; ligatures (ﬀ, ﬁ) are normalised. Inferences are marked **[inference]**.

**Headline.** The primary text of Grossman-Zhou (1993) and Chekhlov-Uryasev-Zabarankin (2005) is not available from a legal copy in this session. The one legal full text I read, Cherny and Obloj (arXiv:1110.6289v3, 2013), states the Grossman-Zhou and Cvitanic-Karatzas results as special cases of its own theorem and prints the explicit cushion-proportional policy (p.22, checked on the rendered page). Its own answer to jumps and parameter uncertainty is nothing: its wealth is assumed max-continuous.

## What the lab already has (step 0)

Ran `scripts/seen_rounds.py --pages "drawdown" --all` and `--pages "Kelly" --all`, then grepped the top pages (not read whole). The lab has drawdown results, not the drawdown-constrained theory. `docs/archive/MAP.md` (lines 143-144, 187-188, 681-682) has volatility-target and drawdown-budget results: a volatility target "nearly halves drawdowns (A holdout 47% → 27%)" and the prop-challenge row sizes an edge to a "5-10% drawdown" budget. `docs/archive/CONFIDENCE_REVIEW.md` (lines 16-17, 57) records R198's 47% maximum drawdown at 1.93 gross. `docs/reviews/room_20261125b/weekend_vrp_reading.md` holds vendor backtest drawdowns (lines 69-96), not theory. The Kelly pages are `docs/reviews/room_20261203/reader_kelly_errors.md` (MacLean-Thorp-Ziemba 2010 draft: full-Kelly and fractional-Kelly properties), `docs/reviews/room_20261203/reader_thorp_rest.md` (Thorp 2006 sections 1-6, 8-10), and `docs/archive/SIZING_EVIDENCE.md`. The last has the only lab mention of the cushion rule, at lines 62 and 88-89: "To lose at most 1 - alpha of the running peak M_t, hold the risky position in proportion to the cushion W_t - alpha M_t. Under log utility, the proportion is the Kelly fraction." That is listed as an untested candidate (line 62), and it is the lab's own summary, not a reading of the paper. `scripts/stake_kelly.py` uses Thorp's rule with venue-failure jumps (the `growth` and `best` functions, lines 32-61); it has no drawdown floor. Conclusion: no lab reader has read GZ, CK or CUZ, and the cushion rule has never been derived or tested in the lab. This report adds the primary-source reading the lab lacks.

## What I read

| Source | Legal URL | Pages read | Status |
|---|---|---|---|
| Cherny, V. and Obloj, J., "Portfolio optimisation under non-linear drawdown constraints in a semimartingale financial model", arXiv:1110.6289v3 (2013) | https://arxiv.org/pdf/1110.6289 (arXiv, legal) | 1-8, 15, 17-18, 21-22 (pages 2, 5, 22 checked on images or in full) | Read as a secondary source that states GZ and CK. Local copy: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203b/reader_drawdown/corpus/cherny_obloj/` (src.pdf, text.txt, q1-q31.txt) |
| Grossman, S. J. and Zhou, Z., "Optimal Investment Strategies for Controlling Drawdowns", Math. Finance 3(3) (1993) 241-276 | Not legally available. Found only as bibliographic records: https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html (no PDF); publisher DOI 10.1111/j.1467-9965.1993.tb00044.x (paywalled) | none | Not read |
| Cvitanic, J. and Karatzas, I., "On portfolio optimization under drawdown constraints", IMA Vol. Math. Appl. 65 (1995) | Only a third-party mirror (typeset.io) turned up in search. Not opened: its legal status is not verified. | none | Not read. Its theorem is taken from CO p.15 and p.22 |
| Chekhlov, A., Uryasev, S. and Zabarankin, M., "Drawdown Measure in Portfolio Optimization", IJTAF 8(1) (2005) 13-58 | No legal full text found. A 2003 draft sits on a UPenn course site (https://www.cis.upenn.edu/~mkearns/finread/drawdown.pdf); the legal status of that copy is not verified, so I did not read it. Record: https://ideas.repec.org/a/wsi/ijtafx/v08y2005i01ns0219024905002767.html | none | Not read |

## Answer 1: the constraint and the optimal policy

**The constraint (in the legal copy).** Cherny-Obloj, Definition 2.2, p.5: "We say that w is a drawdown function if it is non-decreasing and ∃α1 : 0 < w(x)/x ≤ α1 < 1, x > 0." The constraint is: "We say that (V_t) satisfies the w–drawdown (w-DD) condition if min{V_{t-}, V_t} > w(sup_{u≤t} V_u), t ≥ 0, a.s." The linear case is p.5: "The canonical example of a drawdown function is: w(x) = αx ... To the best of our knowledge this is the only example which has been considered in the literature, including [7, 10, 11, 15, 28]." So the wealth floor is α times the running maximum M_t, the Grossman-Zhou form. Wealth is measured in units of a numeraire N (p.5: "wealth is expressed in units of the baseline asset N and hence the drawdown constraint is relative to our choice of N").

**The problem.** Problem 2.3, p.5: the investor maximises the long-run growth of expected utility, "R_U(V) := lim sup_{T→∞} (1/T) log E[U(V_T)]", over wealth processes in A_w(v0). The horizon is infinite (asymptotic).

**Grossman-Zhou's theorem.** I did not read GZ Theorem 1.1. The legal copy says (p.15, Remark 5.3): "Theorem 1.1 of Grossman and Zhou [15] and Theorem 5.1 of Cvitanić and Karatzas [7] are consequences of the above statement. Namely, they specialise to w = w_α, U = H^(γ) with γ ∈ (0, 1) and a particular (deterministic, constant coefficients) market setup." The paper's own result is its Theorem 5.2 (equivalence), which I did not read in full; its effect is stated on p.2: "the w-drawdown constrained problem with utility U has the same value function as an unconstrained portfolio optimisation problem but with utility U ∘ F_w, where F_w is given explicitly in terms of w."

**The policy, complete market, deterministic coefficients (the case of GZ and CK).** Section 7.2, p.21: "Each asset follows dynamics given by dS̃^i_t / S̃^i_t = µ^i_t dt + Σ_j σ^ij_t dW^j_t ... where µ^i_t and σ^ij_t are bounded deterministic functions and σ_t is invertible." The market price of risk is θ_t = σ_t^{-1}(µ_t − r_t I) (p.21). The unconstrained optimal fraction for H^(p) is, p.22, eq. (22): "π̃*_t = (1/(1−p)) θ'_t σ_t^{-1}" and it is "independent of the time horizon T". Applying the equivalence, the constrained optimal wealth X = M^{F_w}(V*) satisfies, p.22 (checked on the rendered page):

> dX_t = (X_t − w(X̄_t)) Σ_{i=1}^{d} ( (1/(1 − γ(1−α))) θ'_t σ_t^{-1} )^i dS^i_t / S^i_t

where X̄_t is the running supremum of X (the paper's bar notation; in the text extraction it appears as X_t, but the rendered page shows X̄_t). For w(x) = αx this is the **cushion rule**: the risky proportion of wealth is

  (X_t − α X̄_t) / X_t × θ'σ^{-1} / (1 − γ(1−α)).

Here γ is the power exponent of H^(γ) (the "CRRA" utility, p.22: "we recover Theorem 5.1 in [7] by taking U = H^(γ), γ ∈ (0, 1) and w(x) = αx"). The factor θ'σ^{-1} is the unconstrained growth-optimal (Merton-Kelly) fraction for a log investor; the factor (X − αX̄)/X is the cushion. **[inference, from the displayed formula]** The GZ power-utility policy is the Merton fraction divided by (1 − γ(1−α)) and multiplied by the cushion fraction. Under log utility (γ → 0), the factor 1/(1 − γ(1−α)) → 1, so the fraction is cushion × Kelly, the lab's SIZING_EVIDENCE line 88-89 reading. I did not verify the paper's own log section (Section 6, p.17-18, Theorem 6.2 onward) in full; the limit above is my derivation from the power formula.

**Assumptions in the legal copy (in the order the paper states them).**
- Continuous trading, no transaction costs: wealth processes are semimartingales with "(Ft)-predictable process π ... V_t = V0 + ∫ Σ π^i dS^i" (p.4).
- Max-continuity: "We say that a process X is max-continuous if (X_t)_{t≥0} is a continuous process" (p.4). Wealth is required to be max-continuous: "as their wealth processes are max-continuous and strictly positive" (p.4). This is the assumption that rules out jumps in wealth (see answer 3).
- Numeraire N: "We assume that N is max-continuous, strictly positive and N_0 = 1" (p.4).
- Deterministic coefficients, bounded µ, σ, invertible σ, bounded θ with a well-defined long-run limit (p.21) for the GZ/CK case.
- The drawdown function: 0 < w(x)/x ≤ α1 < 1 (p.5).
- Assumption 5.1 (the conditions on U for Theorem 5.2) was not read; its location in the PDF was not checked. The power utility H^(γ), γ ∈ (0,1), is the case in question.
- Horizon: infinite. The policy does not depend on the horizon (p.22).

**Constrained vs unconstrained, Black-Scholes.** The GZ case is in the legal copy as a claim about the value function (p.2): "a (long-run) power utility investor with risk aversion ρ ≥ 0, U(x) = x^{1−ρ}/(1−ρ), and a linear drawdown w(x) = αx, α ∈ (0,1), has the same value function as an unconstrained investor with risk aversion α+ρ(1−α). Note however that the two investors employ different optimal strategies."

## Answer 2: long-run growth under the constraint, and time near the floor

**Growth formula (from p.22, equation displayed as CER):**

- Constrained: CER^w_{H^(γ)}(v0) = |γ| ( r* + (1−α) ||θ*||² / (2(1 − γ(1−α))) ) (p.22, rendered image; the equivalent form is CER_{H(γ(1−α))} + |γ| α r*).
- Unconstrained, same power utility: applying eq. (22) with p = γ gives |γ| ( r* + ||θ*||² / (2(1−γ)) ) **[inference: eq. (22) and the formula on p.22 give this by substitution]**.

**Comparison [inference, my algebra].** Let K = ||θ*||²/2. Writing K = ||θ*||²/2, the constrained growth is γr* + γ·(1−α)K/(1−γ(1−α)) and the unconstrained is γr* + γK/(1−γ), so the comparison is between the coefficients (1−α)/(1−γ(1−α)) and 1/(1−γ). Since (1−α)(1−γ) = 1 − γ − α + αγ < 1 − γ + αγ = 1 − γ(1−α) for α > 0, the constrained coefficient is strictly smaller. So the constraint lowers the long-run growth rate at every γ ∈ (0,1) and every α ∈ (0,1). Under the same risk-aversion reading (p.2), the constrained investor with risk aversion ρ behaves like an unconstrained one with α + ρ(1−α) > ρ, i.e. more risk-averse, which is consistent with a lower growth rate. The paper does not state this comparison in words; the statement is my reading of the formula.

**Time near the floor.** The legal copy does not give the expected time spent near the floor, the occupation time of the cushion, or the distribution of the drawdown. I searched the extracted text for "boundary", "reflect", "spend", "occupation", "time spent" and found nothing relevant. This is a gap; GZ's paper may contain it, but I did not read GZ.

## Answer 3: jumps and parameter uncertainty

**Jumps.** The legal copy excludes jumps by construction. The admissible wealth processes must be max-continuous (p.4, quoted in answer 1), so a wealth process cannot jump through the floor. Definition 2.2 (p.5) requires the constraint on the left and right limits, "min{V_{t-}, V_t} > w(sup V_u)", so a jump that crosses the floor is simply inadmissible: the model has no statement of what happens afterwards. On asset jumps, p.5 says: "if we consider the case when S̃^i may only have jumps which are negative, totally inaccessible and unbounded, then A(v0) is the same for all continuous numeraires and corresponds to wealth processes with no short selling restriction." That is a numeraire remark, not a jump-loss model. A venue failing and keeping its deposit is not modelled in CO. **[inference]** A deposit loss through a failed venue is a negative jump in the stake's wealth, so it falls outside the framework. The floor guarantee therefore holds only for continuous trading and is silent on venue failure.

**Parameter uncertainty.** I searched the full extracted text for "uncertain", "ambigu", "robust", "misspecif", "model risk", "estimat" and found nothing. The paper assumes known deterministic coefficients (p.21). **Parameter uncertainty is not treated in the legal copy.** CUZ 2005 and GZ 1993 were not read, so I cannot say whether they treat it.

**Why this matters (stated, not from the paper).** Chekhlov et al. are cited in CO p.2 as the source of a motivation: "typically many investors have a stop-loss provision and a large drawdown would result in a sudden withdrawal of capital from the fund, see Chekhlov et al. [4]." The motivation is the owner's situation; the model is not.

## Answer 4: for the lab (inference, marked)

**What the tool does.** `scripts/stake_kelly.py`, `growth` (lines 32-41): g(φ) = r + φ(L m − r) − (φL s)²/2 + Σ_v λ_v ln(1 − φ d_v (1 − rec)). Here φ is the stake fraction of the owner's wealth in the book at leverage L, d_v the deposit share at venue v, λ_v the failure rate, rec the recovery. `best` (lines 44-61) maximises this over φ ∈ [0,1] on a grid. The break-even failure rate, from its docstring (lines 8-12), is λ* = (L m − r)/(1 − rec), independent of the split across venues.

**Numbers from the tool's own functions [measured in a scratch run, not written to the repo].** Base "3 forward pairs": m = 0.0667, s = 0.0199, r = 0.0413 (the tool's constants). Unconstrained Kelly (m − r)/s² = 64.1, far above 1, so the grid cap binds. λ* = (0.0667 − 0.0413)/0.53 = 0.048 per venue per year (all venues at the same rate, Σd = 1). Results from `best(1, m, s, λ, SHARES, rec=0.47)`:
- λ = 0: φ* = 1.0, g = 0.0665.
- λ = 0.05, 0.10, 0.20: φ* = 0, g = 0.0413 (cash).

So the stake is zero at any failure rate above the break-even, and the cushion rule cannot make it positive. **The cushion rule changes the stake only where φ* > 0, that is λ < 0.048.**

**How the cushion rule would change the fraction.** Let W be the stake's wealth and M its running maximum, with floor αM. The cushion rule replaces φ with φ_t = φ* × (W_t − α M_t)/W_t [inference from the CO formula, answer 1]. Consequences, with α = 0.8 (a 20% stake drawdown):
- At a new peak (W = M) the stake is φ*(1 − α) = 0.2 φ*. At λ = 0, that is 0.2 of wealth, not 1.0.
- Far from the peak the stake approaches φ*. Near the floor it goes to zero. The constraint is a multiplicative throttle on the Kelly stake, so it can only shrink the stake relative to the tool's φ*.
- Under the CO formula the growth rate of the constrained investor is below the unconstrained one at the same γ (answer 2). The tool's φ* is a log-growth optimum for the unconstrained book, so the cushion stake is below it on both counts.

**What a jump does to the floor guarantee [inference].** The cushion keeps W ≥ αM only if the loss on any move is smaller than the cushion. A venue failing takes φ d_v (1 − rec) of wealth. At a peak, the floor holds through that failure iff φ d_v (1 − rec) ≤ 1 − α. With the lab's shares (`SHARES`, Hyperliquid d = 0.377, rec = 0.47):
- Single largest venue fails: loss = 0.20 φ. Floor holds for every φ ≤ 1 at α = 0.8.
- All venues fail at once (Σd (1 − rec) = 0.53): loss = 0.53 φ ≤ 0.20 requires φ ≤ 0.377. Simultaneous failure is not a rare case in the model (the failures are not independent under the exchange-closure hazard), so this is the binding bound for a hard floor.
- Venue failure at a loss larger than the cushion breaches the floor at the instant of the jump. The paper gives no bound on that breach; the stake is then below the floor and the cushion rule cannot re-enter the constraint without a rebalance, which is impossible after a closure.

So a 20% floor guarantee against a single venue failure is compatible with φ ≤ 1; a guarantee against simultaneous failures caps φ at about 0.38. The tool's log-growth optimum does not reach either bound except at λ = 0. The lab's stake is zero for any λ above 0.048 regardless of the floor, so the drawdown constraint matters only in the low-failure-rate case the tool already favours. **Weakest link:** the venue failure rates λ are the tool's own hazard estimates (`stake_kelly.py` lines 66-72) and are not measured on the design-gap books; the floor analysis is only as good as those rates.

**What would make the cushion rule the right tool [inference].** It gives a floor under continuous trading only. For a venue failure the right object is a jump-aware floor: the stake that keeps W − Σ_v (loss_v) ≥ αM for the worst single or double failure. That is a different constraint from the continuous-time one and is not in the legal copy.

## What I could not find or verify

1. **Grossman-Zhou (1993), full text:** no legal copy. Theorem 1.1 is quoted only through Cherny-Obloj's Remark 5.3 (p.15). Its time-near-floor results and its own assumptions were not read.
2. **Cvitanic-Karatzas (1995):** only a third-party mirror was found; I did not open it because its legal status is not verified. Its Theorem 5.1 is cited through CO p.15 and p.22. The published pages differ across sources (IMA vol. 65, pp. 35-46 in one record; pp. 77-88 in another); check the Springer record before citing.
3. **Chekhlov-Uryasev-Zabarankin (2005):** no legal full text. The 2003 draft on the UPenn course site was not read (provenance unverified). Their conditional drawdown measure (CDD) is not covered here.
4. **Cherny-Obloj, pages not read:** Assumption 5.1 (location not checked), the log case in Section 6 beyond the heading (p.17-18), and the Section 7.3 incomplete-market example (p.22-23). Pages 1-8, 15, 17-18, 21-22 were read as stated above.
5. **Parameter uncertainty and jumps:** the legal copy does not treat either, so the answer is "not treated", not "treated and fine".
6. **Time near the floor:** not in the legal copy; not verified in GZ.
7. **The lab's "under log utility, the cushion gives Kelly" (SIZING_EVIDENCE line 88-89):** consistent with the power formula's γ → 0 limit (answer 1), but the log section of CO (p.17-18) was not checked against it.
8. **Numbers in answer 4:** computed in `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203b/reader_drawdown/calc.py` by exec of `scripts/stake_kelly.py` (no file written under the repo). The failure rates and the 0.47 recovery are the tool's own inputs, not measured here. The 20% floor is the owner's example, not a stated owner constraint.
