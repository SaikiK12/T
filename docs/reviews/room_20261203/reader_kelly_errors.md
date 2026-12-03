# Reader report: Kelly properties (MTZ 2010) and estimation error (Chopra-Ziemba 1993)

Room 2026-12-03, reader "kelly_errors". Written by a Haiku reader. Every claim below was checked against the extracted text or the rendered page image. Page numbers are PDF page indices (for the MTZ draft these equal the printed page numbers). Quotes are copied character for character from `pdftotext` output; "paraphrase" marks anything else.

**Important limit.** The legal copy I read is the January 1, 2010 draft "Good and bad properties of the Kelly criterion", hosted by Berkeley (see table). It is the earlier version the owner's question names, not the published *Quantitative Finance* 10(7) text. The eScholarship PDF of the published version returned an empty body through the proxy (HTTP 202, 0 bytes), so I could not read it. Where the published text may differ, that is unverified.

## What I read

| Source | Legal URL | Pages read |
|---|---|---|
| MacLean, Thorp, Ziemba, "Good and bad properties of the Kelly criterion", draft dated 1 Jan 2010 (11 pp.; the published QF 2010 version is the same paper per the reference list) | https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf (hosted by the Berkeley course page) | All 11 PDF pages (1-11). Pages 2, 3, 4 and 6 also read as rendered images to check tables and figures. |
| Published QF version (eScholarship, qt5mr5k8qj) | https://escholarship.org/content/qt5mr5k8qj/qt5mr5k8qj.pdf | Not read: HTTP 202, empty body, twice. |
| Chopra and Ziemba (1993), J. Portfolio Management 19(2) | None found. The 1993 article is not on a legal free host in my searches. | Not read. See section D. |

Scratch copies: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203b/reader_kelly_errors/corpus/` (the text of the draft is in `pdf/mtz_aldous.txt`; the per-page text is in `pdf/p1.txt` to `pdf/p11.txt`). The draft's text is saved as `corpus/MacLean_2010.txt` (same folder). No Chopra-Ziemba corpus file exists, because no legal copy was found.

---

## A. MTZ answers

### A1. Good and bad properties of full Kelly (ElogX)

The draft uses the labels "Good" and "Bad" and lists them on PDF pages 5 to 7. "Observations" are on pages 7 and 8.

**Good properties**

- Growth rate (p.5): "Good Maximizing ElogX asymptotically maximizes the rate of asset growth." Cited as Breiman (1961) and Algoet and Cover (1988).
- Time to goal (p.5): "Good The expected time to reach a preassigned goal A is asymptotically least as A in-" (the line is broken in the source; the full statement continues "...creases without limit with a strategy maximizing ElogXN").
- Median (p.5): "Under fairly general conditions, maximizing ElogX also asymptotically maximizes" (continues "median logX"; cites Ethier).
- Never risks ruin (p.5): "The ElogX bettor never risks ruin." Cited as Hakansson and Miller (1975).
- Monotone bet size (p.5): "The absolute amount bet is monotone increasing in wealth."
- Myopic policy (p.5): "The ElogX bettor has an optimal myopic policy." The text adds that this "is a crucially important result for practical use."
- Simulations (p.5): "Simulation studies show that the ElogX bettor’s fortune pulls ahead" (continues "of other 'essentially different' strategies' wealth for most reasonable-sized samples"). The paper's own caveat: "The key again is risk."
- Security trade-off (p.5): "If you wish to have higher security by trading it off for lower growth, then use" (continues "a negative power utility function, δw^δ, or fractional Kelly strategy").
- Competitive optimality (p.6): "Kelly gambling yields wealth" ... "Thus an opponent cannot outperform" (the statement is that X* satisfies E(X/X*) ≤ 1, so Pr[X ≥ tX*] ≤ 1/t). The randomized version gives Pr[X ≥ UX*] ≤ 1/2 with U uniform on [0,2].
- Super St Petersburg (p.6): "Super St Petersburg. Any cost c for the St Petersburg random variable X" and "the larger the cost c, the less wealth one should invest."

**Bad properties**

- Large bets (p.7): "The bets may be a large fraction of current wealth when the wager is favorable and" (continues "the risk of loss is very small"). Example: Slew of Gold, 1984 Breeders' Cup, optimal wager 64% (p.7).
- Fixed fraction (p.7): "For coin tossing, any fixed fraction strategy has the property that if the number of wins equals the number of losses then the bettor is behind." The formula is W_2n = W_0(1 − f²)^n.
- Averaging (p.7): "The unweighted average rate of return converges to half the arithmetic rate of return."

**Observations (p.7-8, not labelled good or bad)**

- "Despite its superior long-run growth properties, Kelly, like any other strategy, can" (continues "have a poor return outcome"). Example (p.7): "making 700 wagers all of which have a 14% advantage, the least of which has a 19% chance of winning can turn $1000 into $18. But with full Kelly 16.6% of the time".
- "Half Kelly does not help much as $1000 can become $145" (p.7).
- "Fallacy: If maximizing ElogXN almost certainly leads to a better outcome" (p.8), with a Samuelson counterexample.
- "It can take a long time for any strategy, including Kelly, to dominate an essentially different strategy." (p.8). Example: 1.0% against 1.1% edge takes "two million trials" for an 84% chance (p.8).

### A2. Fractional Kelly for lognormal assets; growth versus security at f = 1/2

**Formula (p.4).** The text reads: "For the case of a stationary lognormal process and a given δ for utility function δw^δ and α = 1/(1 − δ) between 0 and 1, they both will provide the same optimal portfolio when α is invested in the Kelly portfolio and 1 − α is invested in cash." So fraction α of Kelly corresponds to negative-power utility with δ = 1 − 1/α, which is equivalent to α = 1/(1 − δ). The paper gives two cases: "half Kelly is δ = −1" and "quarter Kelly is δ = −3" (p.4). The mapping is said to be "correct for lognormal investments and approximately correct for other distributed assets" (p.4).

**Limit (p.4).** "This formula does not apply more generally." The coin-tossing case gives f*_δ = (p^α − q^α)/(p^α + q^α), and the paper notes this "is not αf*". So α times the Kelly fraction is a lognormal result only.

**Growth versus security at f = 1/2 (p.4 and p.6; the table is printed as Table 3 in the text layer of p.4).** The paper's table is for blackjack, not lognormal, so it is not the lognormal formula. The row for 0.5 is "0.5 0.89 0.75", under the headers "Kelly Fraction of Current Wealth", "P[Doubling before Halving]" and "Relative Growth Rate". So at half Kelly the probability of doubling before halving is 0.89 and relative growth is 0.75, against 0.67 and 1.00 at full Kelly (row "1.0 Kelly 0.67 1.00"). The growth column is consistent with relative growth = 2x − x² for x the fraction of Kelly (my check: all 12 rows fit exactly; this is my computation, not a statement by the paper).

**Figure 3 (p.4)** shows the same blackjack curves visually. The paper's text says "Graphs such as Figure 3 show that growth is traded off for security with the use of fractional Kelly strategies" (p.3).

### A3. Probability of falling below a fraction of initial wealth, by Kelly fraction

The draft has no formula or simulation for the probability of falling below a fraction of initial wealth. The closest object is Table 3 (p.4), which gives the probability of doubling before halving:

- Exact row copied from the text layer: `0.5 0.89 0.75`
- Header: "P[Doubling before Halving]" and "Relative Growth Rate" (p.4)
- Full table, as text (p.4): 0.1 → 0.999 / 0.19; 0.2 → 0.998 / 0.36; 0.3 → 0.98 / 0.51; 0.4 → 0.94 / 0.64; 0.5 → 0.89 / 0.75; 0.6 → 0.83 / 0.84; 0.7 → 0.78 / 0.91; 0.8 → 0.74 / 0.96; 0.9 → 0.70 / 0.99; 1.0 → 0.67 / 1.00; 1.5 → 0.56 / 0.75; 2.0 → 0.50 / 0.00. The text labels the table rows "Safer", "Less Growth", "Riskier", "More Growth", "Kelly" and "Overkill / Too Risky".

Note on the table layout: the rows are printed in the text layer of page 4, but the rendered page image I viewed does not show the table. I took the numbers from the text layer and checked the Figure 3 curves against the rendered page. I could not confirm the table visually.

### A4. Overbetting versus underbetting, and errors in the estimated mean

- Overbetting (p.3): "Hence it never pays to bet more than the Kelly strategy because then risk increases (lower" (continues "security) and growth decreases, so Kelly dominates all these strategies in geometric risk-return or mean-variance space"). Also: "for processes which are well approximated by continuous time, the growth rate becomes zero plus the risk free rate when one bets exactly twice the Kelly wager." And "As you exceed the Kelly bets more and more, risk increases and long term growth falls, eventually becoming more and more negative." (p.3).
- Underbetting (p.4): "Thus long term growth maximizing investors should bet Kelly or less." Fractional Kelly is "simply a blend of Kelly and cash" (p.4).
- Errors in the mean (p.8): "Given the extreme sensitivity of E log calculations to errors in mean estimates, these estimates must be accurate and to be on the safe side, the size of the wagers should be reduced." Continues on p.8: "the size of the wagers should be reduced."
- Summary (p.8): "For long term compounders, the good properties dominate the bad properties of the Kelly criterion." And "The Kelly and fractional Kelly strategies are very useful if applied" (continues "carefully with good data input and proper financial engineering risk control").
- Chopra-Ziemba, as cited by MTZ (p.1-2): "the mean is much more important than the variances and co-variances" (p.1). "Errors in means versus errors in variances were about 20:2:1 in importance as measured by the cash equivalent value of final wealth" (p.1). "the lower is the Arrow-Pratt risk aversion ... the higher are the relative errors from incorrect means" (p.1-2; the text reads "lower is the Arrow-Pratt risk aversion, RA = −u''(w)/u'(w), the higher are the relative errors from incorrect means" on p.2).
- Turnover (p.2): "Chopra (1993) further shows that portfolio turnover is larger for errors in means than for variances and for co-variances" (the text continues "but the degree of difference in the size of the errors is much less than the performance").

---

## B. Chopra-Ziemba answer (5), through MTZ's reproduction only

I could not read the 1993 article (section D). The numbers below come from MTZ's Table 1 on **PDF page 2** of the draft, which cites "Source: Chopra and Ziemba (1993)". They are secondhand, but the table is an image on page 2 that I read directly.

**Table 1 (as printed on p.2): average ratio of certainty-equivalent loss.**

| Risk tolerance (as printed) | Means vs covariances | Means vs variances | Variances vs covariances |
|---|---|---|---|
| 25 | 5.38 | 3.22 | 1.67 |
| 50 | 22.50 | 10.98 | 2.05 |
| 75 | 56.84 | 21.42 | 2.68 |

Bottom row of the same table: "Error Mean 20", "Error Var 2", "Error Covar 1", i.e. **20 : 2 : 1** for means : variances : covariances (also quoted in the p.1 text, "about 20:2:1 in importance as measured by the cash equivalent value of final wealth"). The arrows in the table give the pairwise ratios: means/variances ≈ 10, means/covariances ≈ 20, variances/covariances ≈ 2. My check: the averages across the three risk-tolerance rows are 28.2 (means/covariances), 11.9 (means/variances) and 2.1 (variances/covariances), so the pairwise arrows are the approximate averages, not the row values.

**Footnote (p.2), as printed:** "Risk tolerance = R_T(w) = 100 / (½ R_A(w)) where R_A(w) = −u''(w)/u'(w)." The footnote reads as printed; I did not verify the 100 and ½ constants against the 1993 article.

**Dependence on risk tolerance (p.2).** The ratios rise with risk tolerance: means-vs-covariances goes from 5.38 to 56.84 as risk tolerance goes from 25 to 75. The text says the same thing in words: "the lower is the Arrow-Pratt risk aversion ... the higher are the relative errors from incorrect means". So less risk-averse investors are more hurt by mean errors.

**Figure 1 (p.2)**, read from the image and approximate: at error magnitude k = 0.20 the mean-error loss is about 10% of cash equivalent, against roughly 1% for variances and under 1% for covariances. The x-axis runs from 0 to 0.20 only.

**Turnover (Figure 2, p.3)**: turnover for mean errors is far larger than for variance or covariance errors at every error size from 5% to 50% (text reading of the figure; the source is Chopra 1993).

**Other secondhand numbers (not verified, from search snippets only):** a 2014 paper's summary claims "11 times as damaging as errors in variances and over 21 times as damaging as errors in covariances". A Lund University thesis (lup.lub.lu.se, 2003 per search snippet) says it re-ran the design and found a much smaller mean-error effect. Neither source was read in full, so I do not rely on them.

---

## C. Inference for the lab (answer 6). This is my inference, not a claim by the authors.

**Setup.** The lab's in-sample mean m̂ is out of sample realized at a fraction k of its level, with k between 0.37 and 0.56. So the true mean is m = k·m̂. The lab bets half Kelly on m̂: f = ½·f*(m̂). Let y = f / f*(m) = (½)/k be the bet as a multiple of the true Kelly fraction.

**Results (lognormal, continuous-time formula; relative growth = 2y − y², the standard form that the paper's own zero at double Kelly, p.3, and the 1.5 → 0.75 row of Table 3, p.4, both fit):**

| Kelly-error case | k | Bet as multiple of true Kelly, y | Relative growth 2y − y² |
|---|---|---|---|
| Worst (mean kept least) | 0.37 | 1.35 (35% over true Kelly) | 0.88 |
| Middle | 0.47 | 1.06 | 1.00 |
| Best (mean kept most) | 0.56 | 0.89 | 0.99 |

Reading this as the paper would: at k = 0.37 the lab is in the zone the paper calls overbetting ("it never pays to bet more than the Kelly strategy", p.3). Half Kelly on an overstated mean is near true Kelly, not a safety margin. At k = 0.37 the bettor gets about 88% of the growth available at the true edge (my computation; the drawdown effect is not quantified here).

**If the lab uses "shrink the edge to half, then bet half Kelly" (a quarter of in-sample Kelly):** y = 0.25/k, giving y between 0.45 (k=0.56) and 0.68 (k=0.37), and relative growth 2y − y² between 0.69 and 0.90. That is the safer case, but it also gives up about 10 to 30% of the growth available at the true edge, and it still depends on k being stable over time.

**What the Chopra-Ziemba ratio adds (inference).** If the mean is the dominant error (about 10 times variance errors, B above), then a shrinkage fix on the mean matters much more than a fix on the variance. A half-Kelly sizing that ignores the mean error is not robust to a 44-63% shortfall. That shortfall is far outside the paper's tested range (error magnitude to k = 0.20 in Figure 1, p.2). So the paper cannot tell us the size of the loss at k = 0.37-0.56; the extrapolation is mine, and the Chopra-Ziemba effect could be smaller than reported (see the Lund thesis lead in B, unverified).

**Implications I would check before a money rule (labelled as my reasoning):**

1. Do not treat half Kelly as a margin when the in-sample mean is known to be overstated by 1.8 to 2.7 times. Size on a shrunk mean, not on the in-sample mean.
2. Use the paper's warning on errors in means: "the size of the wagers should be reduced" (p.8). This supports a shrink-first rule, not a fixed fraction.
3. Measure the realized-to-in-sample ratio k on each book and each period (here 0.37-0.56), and size on the lower end of that range, not the middle.
4. The lognormal formula is the only one the paper certifies for fractional Kelly. The lab's fat-tailed or non-lognormal books need the coin-toss warning (p.4): "This formula does not apply more generally."
5. The paper's own message on growth and security is that less than Kelly trades growth for security (p.5, p.8). A shrunk-mean half Kelly is closer to that trade than a plain half Kelly, but its drawdown is not quantified here.

What I did not check: the lab's own k values (0.37-0.56) are taken from the request, not from `data/`. The 2x − x² form is my derivation for lognormal continuous-time growth; I checked it against the paper's zero at double Kelly and the blackjack growth column, not against an independent derivation.

---

## D. What I could not find or verify

- **Published QF 10(7) text.** The eScholarship PDF (https://escholarship.org/content/qt5mr5k8qj/qt5mr5k8qj.pdf) returned HTTP 202 with an empty body, both as a direct URL and with a query string. The item page (https://escholarship.org/uc/item/5mr5k8qj) returned no content through WebFetch. So the answers above rest on the January 2010 draft. Its pages may differ from the published version.
- **Chopra and Ziemba (1993).** No legal copy found. The search results pointed to paid reprints only (World Scientific, *Selected Works of William T Ziemba*, 2024; *Handbook of the Fundamentals of Financial Decision Making*, 2013). The 1993 numbers are secondhand from MTZ's Table 1 and Figure 1.
- **Table 3 layout.** The blackjack table is in the text layer of page 4 but does not render visibly in the page image I viewed. Values are from the text layer; the growth column matches 2x − x² exactly.
- **Probability of falling below a fraction of wealth (question 3).** Not in the draft. The paper's security-constraint work is cited as MacLean, Sanegre, Zhao and Ziemba (2004), "Capital growth with security", reprinted in the volume. I did not read that paper and did not look for a legal copy of it in this pass. It is the next source to read if the lab needs drawdown probabilities.
- **Figure readings** (Figure 1 and 2 values, the "about 10%" at k = 0.20) were read by eye from images and are approximate.
- **Search-snippet claims** about other papers (the "11 times" figure; the Lund thesis result; "two million trials" was in the draft, so it is not in this list) were not read in full and are not used as evidence.
- **Not checked:** the lab's measured k (0.37-0.56) against `data/`; the drawdown implications of the shrunk-mean rule (needs a simulation, not done here).
