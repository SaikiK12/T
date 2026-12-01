# How institutional quant research works: reader report (room 2026-12-01)

Question: how do systematic funds and alpha factories choose, test, combine, size, incubate and retire signals?
Scope: institutional side only. Every number below was read from a copy I downloaded and grepped. Where I could not
read the page, the line says so.

## 1. Numbers table

| Quantity | Value | Source (URL) | Exact quote |
|---|---|---|---|
| Number of formulaic alphas published | 101 | https://arxiv.org/abs/1601.00991 (Kakushadze 2016, abstract) | "We present explicit formulas – that are also computer code – for 101 real-life quantitative trading alphas." |
| Average holding period of those alphas | 0.6 to 6.4 days | https://arxiv.org/abs/1601.00991 (abstract) | "Their average holding period approximately ranges 0.6-6.4 days." |
| Average pairwise correlation between alphas | 15.9% (median 14.3%) | https://arxiv.org/abs/1601.00991 (abstract; body Sec. 1) | "The average pair-wise correlation of these alphas is low, 15.9%." |
| Share of the 101 alphas in production | 80 of 101 | https://arxiv.org/pdf/1601.00991 (Sec. 4, Conclusions) | "In fact, 80 of these alphas are in production as of this writing." |
| Returns vs volatility scaling | exponent about 0.76 (symbol lost in text extraction) | https://arxiv.org/pdf/1601.00991 (Sec. 1, eq. 1) | "The returns are strongly correlated with the volatility" |
| Returns vs turnover | no significant dependence | https://arxiv.org/abs/1601.00991 (abstract) | "have no significant dependence on turnover" |
| Data used by those alphas | mostly price and volume | https://arxiv.org/pdf/1601.00991 (Sec. 2) | "mostly "price-volume" (daily close-to-close returns, open, close, high, low, volume and vwap) based" |
| Cost of combining N alphas | linear in N | https://arxiv.org/abs/1603.05937 (abstract) | "the number of required operations scales linearly with N" |
| IC, Sharpe or correlation numbers for alphas in the combination paper | none on the page I read (abstract and Sec. 1 only) | https://arxiv.org/abs/1603.05937 | unverified beyond abstract and intro |
| Out-of-sample decay, published version (JF 2016, 97 predictors) | 26% | https://www.gwern.net/doc/economics/2016-mclean.pdf (mirror of JF paper; DOI page returned 403) | "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication." |
| Post-publication decay (same paper) | 58% | same as above | same quote |
| Publication effect net of bias | 32% | same as above | "We estimate a 32% (58%–26%) lower" |
| Out-of-sample decay, 2013 working paper (82 characteristics) | about 10%, not different from zero | https://ivey.uwo.ca/media/3775549/pontiff.pdf (working paper, May 2013, abstract) | "The average out-of-sample decay due to statistical bias is about 10%, but not statistically different from zero." |
| Post-publication decay, 2013 working paper | about 35% | same as above | "is about 35%, and statistically different from both 0% and 100%" |
| Number of pitfalls in LdP's list | 10 | https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf (2018 version, Exhibit 1) | "The 10 reasons most machine learning funds fail" |
| Share of ideas reaching production | not found in any source I read | none | unverified |
| Idea-to-live time | not found in any source I read | none | unverified |
| Haircut to backtest Sharpe | "50%" is a rule of thumb; the true haircut is nonlinear | https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF (Harvey and Yan Liu 2015) | "The 50% haircut is only a rule of thumb." |
| Number of factors tested in equity research | at least 316 | https://www.man.com/insights/backtesting (Man Group, 2015, citing Harvey-Liu-Zhu) | "document that at least 316 factors have been tested in the quest to explain the cross-sectional patterns in equity returns" |
| True trading costs vs old studies | less than a tenth | https://conference.nber.org/conf_papers/f68262/f68262.pdf (Frazzini, Israel, Moskowitz, abstract) | "actual trading costs are less than a tenth as large as" |
| Live data behind the cost estimate | nearly one trillion dollars of trades, 19 markets, 1998-2011 | same as above | "Using nearly a trillion dollars of live trading data from a large institutional money manager across 19" |
| Live vs pro-forma decay, 1,726 marketed structured strategies | 2.1 to 3.1 percentage points of volatility-adjusted return | https://arxiv.org/pdf/2604.18821 (Chang Liu 2026 preprint; author discloses employment at an asset manager) | "Volatility-adjusted returns decline by 2.1–3.1 percentage points from the pro-forma to the live period" |
| Fundamental law | IR = TC × IC_adj × sqrt(BR) | https://www.cfainstitute.org/-/media/documents/support/programs/cfa/technical-append-to-analysis-of-active-portfolio-mgmt.pdf (App. eq. A13; sqrt symbol lost in extraction) | "the full fundamental law formula is" |
| Fundamental law (Polakow version) | IR = IC × TC × N (N = breadth) | https://arxiv.org/pdf/physics/0601166v2 (eq. 1.1; sqrt lost in extraction) | "IR = IC × TC × N" |

Notes on the table:
- The 80-of-101 figure is survivorship: these are the alphas the authors chose to publish, not a funnel from ideas to production.
- The McLean-Pontiff numbers are for stock characteristics, not for futures, FX or crypto. They describe decay in published stock anomalies.
- The 2013 working paper and the 2016 JF paper differ (82 vs 97 predictors, 10% vs 26% out-of-sample). I quote the JF figure.
- The Liu preprint comes from an author employed by an asset manager. It is a single source.

## 2. Practices that separate an institutional process from a single researcher

Each practice: what it is, source quote, number if any, and why it matters for a lab with about EUR 2,000.

**P1. Research factory, not one researcher building a whole strategy.**
- What: split the work into stages (data, features, signal, backtest, costs, portfolio, risk). Measure the quality of each stage. Researchers specialise.
- Quote (LdP, GARP copy, Pitfall 1): "Every successful quantitative firm I am aware of applies the meta-strategy paradigm."
- Quote on the alternative: "Wherever I have seen that formula applied to quantitative or ML projects, it has led to disaster."
- Number: none.
- Why it matters here: one person cannot run every stage well. The lab can still keep one stage per cycle and a written quality score per stage (data, mechanism, test, costs, portfolio, money).

**P2. Many weak signals, not one strong one.**
- What: publish or run large families of modest signals, then combine them.
- Quote (Kakushadze 2016, abstract): "We present explicit formulas – that are also computer code – for 101 real-life quantitative trading alphas."
- Number: 101 alphas; 80 in production; average pairwise correlation 15.9%; holding periods 0.6 to 6.4 days.
- Why it matters: low pairwise correlation is what makes a mix work. A lab with one signal has no mix.

**P3. Combine by optimal weights on the covariance matrix, and make it scale.**
- What: weight signals by a Sharpe-type optimisation on their return covariance. Kakushadze and Yu use an algorithm whose cost grows linearly with N, avoiding inversion of large matrices.
- Quote (abstract): "We give an explicit algorithm and source code for computing optimal weights for combining a large number N of alphas."
- Number: cost linear in N. No IC or Sharpe figures on the pages I read.
- Why it matters: for a lab with few signals, equal weight on signals with low correlation is the honest starting point. Optimal weights on a short sample overfit.

**P4. Breadth beats single-bet strength (fundamental law).**
- What: a portfolio's information ratio scales with the signal quality (IC), the implementation efficiency (TC) and the number of independent bets (breadth).
- Quote (CFA technical appendix): "the full fundamental law formula is".
- Number: IR = TC × IC_adj × sqrt(BR). Breadth is the number of independent bets, which depends on correlations.
- Why it matters: a weak signal with many uncorrelated bets can beat a strong single test. Breadth is measured through correlation, not through the count of signals.

**P5. Expect decay after publication and after the sample.**
- What: published anomalies lose return out-of-sample and more after publication.
- Quote (McLean and Pontiff, JF copy): "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication."
- Number: 26% out-of-sample (upper bound on data mining), 58% post-publication, 32% publication effect net of bias.
- Why it matters: a published or widely known signal should be discounted before sizing. A lab idea that is well known is worth less than its backtest.

**P6. Haircut the backtest for the number of tries.**
- What: deflate a Sharpe ratio by the count of tests run. The result is nonlinear: strong Sharpe ratios lose a small share, marginal ones lose most.
- Quote (Harvey and Liu): "The 50% haircut is only a rule of thumb."
- Number: at least 316 equity factors tested (Man Group summary of Harvey-Liu-Zhu).
- Why it matters: the lab runs many tests. A single t-test net of costs is not enough. The deflated Sharpe ratio (LdP Pitfall 10) gives the same idea.

**P7. Costs are measured on live trades, and most of the strategy's capacity is about costs.**
- What: real trading costs and price impact come from live fills, not from assumed spreads. Strategies differ in how many dollars they can hold.
- Quote (Frazzini, Israel, Moskowitz): "actual trading costs are less than a tenth as large as"
- Number: on a trillion dollars of live trades, costs were under a tenth of earlier estimates. Short-term reversals were the most cost-constrained.
- Why it matters: a lab with EUR 2,000 pays a larger share of costs than a fund. Costs must be measured on the lab's own fills before any signal is called alive. The cost share (costs as a percent of gross) is not given in the page I read; unverified.

**P8. Backtests are not research tools by themselves.**
- What: a backtest tests a claim. The claim must come first, from a mechanism or a story that can be checked.
- Quote (LdP Pitfall 2 header): "research through backtesting" is listed as a pitfall; the solution column is "Feature importance analysis".
- Number: none. LdP lists 10 pitfalls and a solution for each.
- Why it matters: this matches the lab's own rule that the mechanism comes before the test.

**P9. Walk-forward is not enough; use purged and combinatorial validation.**
- What: remove overlapping samples between training and test (purging, embargo), and test many splits rather than one walk-forward path.
- Quote (LdP Pitfall 9): the solution is "Combinatorial purged cross-validation" (table in Exhibit 1).
- Number: none on the pages I read.
- Why it matters: one walk-forward path gives one noisy result. Many splits give a distribution.

**P10. Live versus backtest decay is real, and the lab should expect it.**
- What: marketed backtests lose return once live.
- Quote (Liu 2026 preprint): "Volatility-adjusted returns decline by 2.1–3.1 percentage points from the pro-forma to the live period"
- Number: 2.1 to 3.1 points of volatility-adjusted return, across 1,726 strategies from ten institutions. Author disclosed a link to an asset manager.
- Why it matters: the lab's live test should have a stated expected decay before the money goes in. Reader's suggestion, not from a source: plan for a decay of the same order as the 2.1 to 3.1 points until the lab's own live record says otherwise.

**P11. Diversify across books that are close to uncorrelated.**
- What: equal weight over books with low correlation often beats one book.
- Quote (Kakushadze 2016, body): "The average (median) pair-wise correlation of these alphas is low, 15.9% (14.3%)."
- Number: 15.9% mean pairwise correlation.
- Why it matters: the lab's own books (see its design-gap work) should be checked for pairwise correlation before sizing.

**P12. Keep a record of what each stage costs and what it returns, so bad stages are found.**
- What: the factory measures each stage's quality over time. A stage with no output is stopped.
- Quote (LdP Pitfall 1): "Quality is independently measured and monitored for each subtask."
- Number: none.
- Why it matters: this is the practice the lab can copy without capital. A written score per stage per cycle costs no money.

## 3. What I could not read

- SSRN 3104816 (LdP): HTTP 403 for papers.ssrn.com. I read the GARP-hosted PDF, dated First version Dec 25, 2017 and This version Jan 27, 2018. It is the same paper by its title and text. The GARP copy is unverified against the SSRN copy.
- McLean-Pontiff: Wiley DOI page returned 403. I read the JF text from a gwern.net mirror, and the 2013 working paper from Ivey.
- Grinold and Kahn, Active Portfolio Management: not read. The formula comes from a CFA technical appendix and an arXiv paper (Polakow, physics/0601166) that restates it.
- Clarke, de Silva and Thorley (2002 FAJ; 2006 JOIM): FAJ not free; JOIM link returned a 404 page.
- Harvey and Liu "Backtesting" (SSRN 2345489): SSRN returned 403. I read the Duke copy of the same paper (P120, Harvey and Yan Liu, JPM 2015).
- Kakushadze and Yu (arXiv 1603.05937): I read the abstract and introduction. No IC, Sharpe or correlation figures were found in those parts. The rest of the paper is unverified.
- Frazzini, Israel, Moskowitz: read the NBER conference PDF abstract and introduction; the half-life analysis and cost shares were not checked.
- Suhonen, Lennkh and Perez (JPM 2017, 215 live strategies): not read. Known only from a secondary summary, unverified.
- AQR and Man AHL decay or incubation studies: no legal copy found. Man Group's backtest article was read; it is a summary of Harvey-Liu, not a fund's own data.
- Share of ideas that reach production, time from idea to live, and cost as a share of gross return for institutional funds: no primary source I could read gave these numbers. All three are unverified.
