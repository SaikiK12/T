# Reader report: Thorp (2006), "The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market", Handbook ch. 9, sections 1-6 and 8-10

Reader: reader_thorp_rest (Haiku room, 2026-12-03). Scope: the unread sections of the chapter. Section 7 was read by the lab and is not reported here, except one incidental cross-reference (marked).

Page convention: printed Handbook page = PDF page + 384 (checked against the running headers on every page; PDF p.3 = printed 387). Quotes are copied from the extracted text, and each one was checked by script against the page it is cited to.

## What I read

| Item | Copy and pages | Status |
|---|---|---|
| Thorp 2006, Handbook ch. 9 | https://www.gwern.net/doc/statistics/decision/2006-thorp.pdf (downloaded, 319 KB, 44 PDF pages = printed 385-428). The 1997 fallback was not needed and not used. | Copy used. |
| Sec. 1 Introduction | p.387 | read in full |
| Sec. 2 Coin tossing, Theorem 1, Example 2.1 | pp.388-391 | read in full |
| Sec. 3 Formulas 3.1-3.5, Examples 3.1-3.4 | pp.392-398 | read in full |
| Sec. 4 The long run, Tables 1-2 | pp.398-399 | read in full |
| Sec. 5 Blackjack, eqs. 5.1-5.2, Table 3 | pp.399-401 | read in full |
| Sec. 6 Sports betting, eqs. 6.1-6.2, Examples 6.1-6.2, Tables 4-5 | pp.401-405 | read in full |
| Sec. 7 | pp.406-415 | not read (lab's). Incidental: the 7.4 correction note (p.414) and the "half Kelly" sentence (p.415), cited as cross-references only. |
| Sec. 8 Case study, 8.1-8.4, Tables 7-8, eqs. 8.1-8.4.2 | pp.415-419 | read in full; Table 8 layout is garbled in the text, values read in column order |
| Sec. 9 My experience | pp.419-420 | read in full |
| Sec. 10 Conclusion | p.420 | read in full |
| Appendix A (integrals), B (Tucker's derivation of 3.1), C (expected time) | pp.421-427 | read as text; not re-derived line by line. Appendix C read to the result n = ln(lambda)/g(f) (p.427). |
| References | p.428 | not needed |

Recomputed by script (scratch only, in the session scratchpad, nothing written to the repo):
- Example 2.1: g(.06) = .0018011, doubling time ln2/g = 384.9 trials (text: about 385); fc = .11971 (text: .11973). Match.
- Example 3.1 and 3.2 with eq. 3.1 (p.392) and the substitutions on p.393-394: P = .91416 and P = .92139. Match the printed .9142 and .9214.
- Table 1 (p.398): the printed column is sqrt(R). Recomputed sqrt(R) = 2.236, 3.604, 1.581. Text gives 3.606 for the middle row; Table 1 gives 3.604. The recomputed value agrees with the table.
- Table 3 (p.401): all 12 printed f* values reproduced to the printed digits (for example a = 1/3 gives .012001).
- Eq. (6.1) (p.403): f1* = (c+d)/2, f2* = (c-d)/2 with the printed c and d. Grid search on p1 = .53, p2 = .55 gives (0.0595, 0.0995); the formula gives (0.0594, 0.0996). Match.
- Special case p1 = p2 = p (p.404): f* = m/(1+m^2) per coin, against m sequentially. Recomputed, matches.
- Example 6.2 (p.404): f* = m/(2(2c+m)) recomputed by differentiating g(f). Correct.

## A. Section summaries

**Sec. 1, Introduction (p.387).** Frames the problem as choosing the bet size, and names Kelly's log-utility criterion and Shannon's introduction of it. The simplest case is even-money bets with positive expectation, where the rule is to bet a fraction of capital equal to the expectation, "modified somewhat in practice (generally down)".
- Quote: "bet a fraction of your current capital equal to your expectation." (p.387)

**Sec. 2, Coin tossing (pp.388-391).** Defines fixed-fraction betting and the growth rate g(f) = p log(1+f) + q log(1-f) (p.389). Gives Theorem 1 (i)-(vi): g>0 gives growth to infinity; g<0 gives ruin almost surely; f = fc is the boundary; Kelly (f* = p-q) is asymptotically optimal in terms of both E log X and time to reach a goal. Example 2.1 (p = .53) gives f* = .06 and about 385 trials to double.
- Quote: "measures the exponential rate of increase per trial." (p.389)
- Quote: "If g(f ) < 0, then limn→∞ Xn = 0 almost surely" (p.389, Theorem 1(ii))
- Quote: "Applying Theorem 1(vi), f ∗ = p − q = .53 − .47 = .06." (p.391)
- Uneven payoffs (b:1 win, loss 1): f* = (bp-q)/b (p.391). "Arguments using calculus yield f ∗ = (bp −q)/b" (p.391). Thorp also notes the general case with loss a: f* = m/ab with m = bp - aq (p.391).

**Sec. 3, Optimal growth formulas for practitioners (pp.392-398).** Gives formulas, all in the continuous (Brownian) approximation, for: the probability that wealth ever reaches a goal in n trials (3.1, p.392); the probability of ever falling to a fraction x of the start (3.2, p.394); the probability of being above a value at time n (3.3, p.395); the expected time to a goal (p.396); and how two fixed fractions compare over n trials (3.4-3.5, pp.396-397).
- Quote (eq. 3.1, Brownian first-passage formula, printed as "= N (−α − β) + e−2ab N(α − β)", p.392).
- Quote: "Prob(·) = x ∧ (2m/s 2 ) where ∧ means exponentiation." (p.394, eq. 3.2). With Kelly this is P = x (p.395: "P (Vk (f ∗ ) ⩽ x for some k ⩾ 1) = x.").
- Quote: "approximation is only “good” for “large” n" (p.394).

**Sec. 4, The long run (pp.398-399).** Asks when Kelly "dominates" a neighbouring fraction. The answer is that dominance can be very slow. Example 4.1 and Tables 1-2: after 10,000 trials f* = .02 is only about half a standard deviation better than f = .01 or .03.
- Quote: "standard deviation advantage over its neighbors" (p.398)
- Quote: "dominate a specified neighbor by a specified probability, can vary without limit." (p.399)

**Sec. 5, Blackjack (pp.399-401).** The Kelly fraction is smaller than the coin-toss fraction with the same expectation, because variance exceeds 1 (p.399). Waiting bets change the answer. In Case 2 (linked bets on favourable and unfavourable situations, eq. 5.2), the favourable fraction falls as the waiting-bet ratio a rises; the expected gain per expected bet is .02(1-a)/(1+a) (p.400). Table 3 gives f* against a, recomputed and matching.
- Quote: "In particular the variance is generally more than 1" (p.399)
- Quote: "The expected gain divided by the expected bet is" (p.400)
- Quote: "favorable situations is less in this case" (p.400)

**Sec. 6, Sports betting (pp.401-405).** A field test with a $50,000 bankroll in 1994 (see D). Simultaneous bets: eq. (6.1) gives the joint optimum for two independent bets. Example 6.2 (correlated bets) shows that the optimal fraction per bet rises as correlation falls: from m/2 at correlation 1, through m/(1+m^2) at correlation 0, to 1/2 at correlation -(1-m)/(1+m) (Table 5). Thorp states that covariance is not enough for an exact solution, and the whole joint distribution is needed (p.405).
- Quote: "In the special case p1 = p2 = p, d = 0" (p.404)
- Quote: "may be written f ∗ = m/(1 + m2 ) as the optimal" (p.404)
- Quote: "The result is f ∗ = m/(2(2c + m))" (p.404)
- Quote: "We need to use the entire joint distribution to construct the g function." (p.405)
- Quote: "pairwise correlation" with "that has been estimated at .5 (Griffin, 1979, p. 142)" (p.404): blackjack hands at one table have pairwise correlation about .5.

**Sec. 8, Case study (pp.415-419).** XYZ Corp. (a pseudonym), a margin portfolio of BioTime, Berkshire, the S&P 500 and T-bills. Quaife's Kelly optima (Table 8) are given at no borrowing, 50% initial margin, and unrestricted borrowing. Then 8.3 reports the board's inaction and the outcome. Section 8.4 gives the multi-asset formula in matrix form (8.1-8.2, p.418) and margin and borrowing-cost variants (8.3-8.4.2, p.419).
- Quote: "Note from Table 7 that BRK has a higher mean and a lower standard deviation than" (p.416)
- Quote: "XYZ Corp. was subject to margin requirements of 50% initially and 30% maintenance, meaning" (p.416)
- Quote: "The gains would have been 117.6% and 199.4%, respectively." (p.417)
- Quote: eq. 8.2 "F ∗ = C −1 [M − R]," (p.418), with g∞(f*) = r + (F*)^T C F*/2 (p.418). I checked the algebra: correct.

**Sec. 9, My experience with the Kelly approach (pp.419-420).** A private limited partnership in convertible hedging, managed by Thorp, sized with Kelly from 3 November 1969. Results to May 1998 are summarised in D.
- Quote: "After 20 months, our record as cited was a gain of 39.9%" (p.419)
- Quote: "approximately zero correlation with the" (p.419)

**Sec. 10, Conclusion (p.420).** Long-term compounders should consider Kelly. Investors with less tolerance for intermediate risk "may prefer to use a lesser function". Uncertain probabilities call for a smaller fraction, "to the extent that future probabilities are uncertain" (p.420).
- Quote: "Long term compounders ought to avoid using" (p.420)
- Quote: "Therefore, to the extent that future probabilities are" (p.420)
- Quote: "risk may prefer to use a lesser function." (p.420)

## B. Formulas on simultaneous and correlated bets, with worked numbers

1. Two independent favourable coins, bets f1 and f2 (Example 6.1, p.403). The growth rate is g(f1,f2) = p1p2 ln(1+f1+f2) + p1q2 ln(1+f1-f2) + q1p2 ln(1-f1+f2) + q1q2 ln(1-f1-f2) (printed on p.403). Optimum (6.1, p.403): f1+f2 = c, f1-f2 = d, then f1* = (c+d)/2, f2* = (c-d)/2, with c = (p1p2 - q1q2)/(p1p2 + q1q2) and d = (p1q2 - q1p2)/(p1q2 + q1p2). Recomputed numerically: matches.
2. Alternate form in m_i = p_i - q_i (6.2, p.404). Algebra from (6.1) gives c = (m1+m2)/(1+m1m2) and d = (m1-m2)/(1-m1m2). The printed (6.2) layout is garbled, see Quotes to verify, item 2.
3. Equal p (p.404): f* = c/2 = m/(1+m^2) per coin, versus m for a sequential bet. For m = .06 this is .05978 against .06. Recomputed: matches.
4. Correlated outcomes (Example 6.2, p.404). Two identical coins with joint table c, m, b; then Var(Xi) = 1-m^2, Cor = [4c-(1-m)^2]/(1-m^2) (p.404), and f* = m/(2(2c+m)) (p.404). Table 5 (p.405) lists three cases: correlation 1 gives f* = m/2; correlation 0 gives f* = m/(1+m^2); correlation -(1-m)/(1+m) gives f* = 1/2. The table's c entry for correlation 0 is printed as (1-m^2)/4. That is inconsistent with its own correlation formula (it gives correlation +0.113 when m = .06). Independence requires c = (1-m)^2/4. See Quotes to verify, item 1.
5. Waiting bets (eq. 5.2, p.400): g(f) = .5[.51 ln(1+f) + .49 ln(1-f)] + .5[.49 ln(1+af) + .51 ln(1-af)]. The optimal favourable fraction falls from .02 (a = 0) to 0 (a = 1). Table 3 (p.401) values recomputed.
6. Multi-asset, continuous model (8.1-8.2, p.418): m = r + F^T (M-R), s^2 = F^T C F, F* = C^{-1}[M-R] (requires C invertible, p.418). With no correlation, f_i* = (m_i - r)/s_ii (p.418). Thorp's note: two share classes with a fixed price ratio make C singular (p.419).
7. Margin constraint (8.3, p.419): |f1| + ... + |fn| <= 1/q.
8. Borrowing and short-rate variants (8.4.1-8.4.2, p.419): drift m is reduced by e_s f- (short), or by e_b (f+ - 1) plus e_s f- when the long fraction exceeds 1.

## C. Long run, drawdowns and ruin, estimation error

- Long run, time to goal: n(C,f) = (ln C)/g(f) expected trials, minimal at f* (p.396). Appendix C gives n(lambda, f) = ln(lambda)/g(f) (p.427, "is the expected number of trials."). Theorem 1(v) (p.390) says the Kelly strategy asymptotically minimises expected time to a goal.
- Quote: "According to Theorem 1(v), the optimal growth strategy asymptotically minimizes the" (p.396)
- Dominance over a neighbour is about sqrt(n) (Tables 1-2, p.399): "The ratio (g2 − g1 )/s2 is R times as large so the same level of dominance takes R times as long." (p.399). Case 2 (independent games) takes R times as long as Case 1 (same bets), where R = 5 for f = .01 against .02 (Table 1: 2.236 as sqrt R).
- Quote: "So it takes two million trials to have an 84% chance of the" (p.399). Thorp's 1% against 1.1% edge example.
- Drawdowns: probability of ever falling to a fraction x is x^(2m/s^2) (3.2, p.394). For Kelly it is x (p.395). Thorp: "find the frequency of substantial bankroll reduction to be uncomfortably large." (p.395). Cross-reference, lab's section 7 (p.415, not my reading): half Kelly gives the chance of ever losing half the capital as 1/8, against 1/2 at full Kelly.
- Ruin: "ruin is almost sure" above the growth threshold (p.390). Thorp's remedy for drawdown is underbetting: "This also offers a margin of safety in case the betting situations are less" (p.395).
- Overbetting is penalised more than underbetting: "The reason is that using too large an f ∗ and overbetting is much more severely penalized" (p.402, quote verified with the wording "overbetting is much more severely penalized than using too small an f").
- Estimation error, direct statements:
  - "our point estimates of the statistics in Table 7 are uncertain" (p.416; the verified line reads "process which generates securities returns is not stationary and our point estimates of")
  - "necessarily short, which introduces more uncertainty" (p.417)
  - "We would expect returns in the future to regress towards the mean so" (p.417)
  - "“fractional Kelly” is prudent to the" (p.417), "to the extent the results of the Kelly calculations reflect uncertainties"
  - Sensitivity (p.417): conservative inputs give fractions 1.65, .17, .18, -1.00 and a mean growth rate of ".19". Quote: "The mean growth rate was .19" (p.417).- Approximation caveat: the formulas hold "for “large” n" (p.394).

## D. Thorp's own practice

- The chapter does not name Princeton-Newport or Ridgeline. A grep of the full text finds neither name. The only fund is the partnership in section 9.
- Partnership (p.419): "a private limited partnership, specializing in convertible hedging, which I managed." It started on 3 November 1969. It compounded at about 20% a year with a standard deviation of about 6% and "approximately zero correlation with the" market (p.419, p.420).
- Results (pp.419-420): 39.9% in the first 20 months, against +4.2% for the Dow Jones Industrial Average. By May 1998 "Ten thousand dollars would, tax exempt, now be worth 18" million (p.419). Thorp reports about $80 billion of action, "one and a quarter million individual" bets averaging about $65,000, and hundreds of positions at a time (p.420).
- Leverage: section 9 gives no leverage figure for the partnership. The only leverage figures are in the case study, for XYZ (not Thorp's fund): 50% initial margin and 30% maintenance (p.416), with Table 8 showing the portfolios (p.417).
- Sports betting (pp.402-405): a field test with $50,000 of bankroll, bets sized by Kelly (p.402), 101 days in early 1994, profit $123,000 (about $68,000 and $55,000 by sport type), expected about $62,000 and $27,000 (p.402). Average expected edge about 6%, action about $2 million (p.403). "The farthest we had to invade our bankroll to place bets was" about $10,000 (p.403). The stated reason for conservative sizing is overbetting, quoted in C. He stopped because the bets needed an on-site person in Nevada and cash transport (p.405): "We believed this was very risky."
- Thorp's own words on conservatism: "model were deliberately chosen to be conservative" (p.402; the expectation estimates were chosen conservatively on purpose).

## E. Proposal (mine, not Thorp's; labelled as a proposal for the lab)

1. Size the three carry books jointly with F* = C^{-1}(M - r) (eq. 8.2, p.418), using their covariance matrix, not three separate f = m/s^2 values. Thorp's own example (p.404-405) shows that correlation changes the optimum, so the book correlations (about -0.04 normal, 0.35 crash) must enter the size.
2. Build C for the crash regime as well as the normal regime, and size on the more conservative one. Thorp says covariance is not enough for an exact discrete solution (p.405). My inference: the matrix formula (8.2) is a Gaussian approximation, so check tail co-movement by regime before trusting it.
3. Shrink the edge before sizing: use half the in-sample m (lab rule) and apply the Thorp fraction, f = c * f*, with c = 1/2 as the default. Use eq. (3.2) to check the drawdown chance: P(fall to x) = x^(2m/s^2), so half Kelly reduces the drawdown exponent (cross-reference p.415, lab's section 7).
4. For decay, use the time-to-goal formula n = ln(C)/g(f) (p.396) at the decayed g, not at the in-sample g. Since n is proportional to 1/g, a drop of g by 30% raises the expected time to a goal by a factor of 1/0.7, about 1.43. My inference: state the horizon as ln(C)/g_t along the expected decay path g_t, not as one number.
5. Do not judge sizes by "how long until Kelly dominates". Dominance over a neighbour grows like sqrt(n) (p.399), so a test of two sizes needs many years; decide on the drawdown exponent and the robustness run in C instead.
6. Price the estimation error explicitly: run Thorp's sensitivity (p.417), with conservative means and s.d. at the lab's own inputs, and report the growth rate and its s.d.

## Quotes to verify

Each item lists the printed page; the layout in the text is garbled in these places, so check against the PDF page image.

1. Table 5 (p.405): the c value for correlation 0 is printed as "(1 − m2 )/4". With correlation formula Cor = [4c-(1-m)^2]/(1-m^2) (p.404), correlation 0 needs c = (1-m)^2/4. My recomputation with m = .06: printed c gives correlation +0.113; corrected c gives 0.000 and f* = .05978 = m/(1+m^2).
2. Eq. (6.2) (p.404): the printed f1* and f2* appear swapped against eq. (6.1) (p.403). From (6.1), f1* = m1(1-m2^2)/(1-m1^2 m2^2), which gives .0594 for m1 = .06, m2 = .10. The printed expression for f1* gives .0996 (that is f2*). The c and d layout is also garbled in the text.
3. Table 1 (p.398): the middle-row R is printed as 3.606 in the text and as 3.604 in the table. Recomputed: 3.604.
4. Equation (3.1) and the sign of the exponent: the 1997 version had the exponent off by a factor of 2 (Sec. 7.4, p.414: "were off by a factor of 2, which I had inadvertently dropped"). The 2006 version is the one used here. Do not cite the 1997 version.
5. Table 8 (p.417): the layout is garbled. Column values read as no borrowing .63/.37/0/0, 50% margin 1.50/.50/0/-1.00, unrestricted 6.26/1.18/12.61/-19.04 (weights, each column sums to 1.00 or 1.01). The growth-rate row reads as mean .36/.62 (no borrowing / 50%) and s.d. .29/.45, consistent with the text's use of .36 and .62 on p.418. Check the unrestricted entries (2.10, 2.03) against the page image.
6. Equation (3.3) (p.395): I did not recompute P = .7947 and P = .7433. The formula is printed clearly enough, but the normalisation of a and b is not stated.
7. Appendix C (pp.423-427): I read the integrals as text and did not re-derive them. The result n = ln(lambda)/g(f) (p.427) is what the paper states. The derivation may have typos.
8. The 1994 sports-test numbers (p.402-403) are the author's own. The $68,000 and $55,000 split and the $62,000 and $27,000 expectations are as printed. I did not check them against any data.
9. Section 9 (p.419): "On November 3, 1969" is quoted by the author from his 1971 paper. I did not check the 1971 paper or any lab file for the date.
