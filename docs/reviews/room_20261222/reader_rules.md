# Best measured rule per trading decision (out of sample, net of cost)

Read 2026-12-22. Tags on every claim:
- **[page]** read in the paper's extracted PDF text (PDF page number given, not the journal's).
- **[summary]** from a search or web-fetch summary; not read on the page.
- **[not read]** the source was refused or not found.
Extracted texts are in `/tmp/claude-0/s/502728273239/scratchpad/readerB/txt/<name>.txt`.

## Read this first
- **Almost no "winning rule" is out of sample, net of cost and after its own publication all at once.** The strongest ones are walk-forward on history that the authors had already seen.
- **Where a rule adapts and beats a fixed one, the gain is small or depends on the data set.** The exceptions claimed are volatility-timed momentum and trend speed, and both are gross or weakly costed.
- **Most robust facts:** shrink toward the dumb weight (1/N, equal weight, zero); never trade all the way to the target; expect a published edge to lose about half.
- **Lab overlap.** `scripts/seen_rounds.py --pages` for the 11 topics hit only "volatility targeting" (sizing_v1, SIZING_EVIDENCE, DIRECTION) and "regime switching" (EDGE_MAP). Those pages were not opened. Multi-word queries require all words, so the other "no hit" results are weak.

---

## 1. Size when the edge is estimated with error
**Best measured:** combine 1/N with an estimated mean-variance rule, weight set by the estimated errors (Tu and Zhou 2011, JFE 99:204-215).
- **Formula** [page tz p3-4]: `w_c = (1 - d) w_e + d w`, `w = (1/g) S^-1 m` with `S = T/(T-N-2) x sample covariance`; optimal `d* = p1/(p1+p2)` (eq 7), where p1 is the loss from the bias of 1/N and p2 from the variance of w. It uses `c1 = (T-2)(T-N-2)/((T-N-1)(T-N-4))` and needs T > N+4. The weights are fractions of wealth; g is relative risk aversion.
- **Evidence:** the paper compares on simulations and real data sets with T from 120 to 6000 months [page p6-8]. It says the combinations improve on 1/N "in most scenarios", not all (p4). Numbers net of cost were not extracted.
- **Contradiction** [page rev, arXiv 1811.08255]: a review finds that only the Kan-Zhou three-fund rule and the equal-weight/minimum-variance mix beat 1/N or minimum variance in most data sets. FF-4 Sharpe (monthly): 1/N 0.1563, ew-min 0.3391, mv-min 0.4355. Tu-Zhou mixtures do not dominate 1/N or minimum variance. Kan and Lassance report the three-fund rule often fails to beat naive [summary].
- **Kelly:** shrunk Kelly `f = k f*` with `0<k<1` (Baker and McHale 2013, two-outcome bets) [summary; exact k formula not read, publisher refused]. Metel (arXiv 1701.02814) cites it [page]. Chu, Wu, Swartz give Bayes fractions under asymmetric loss `(c1 1{f>k} + c2)|f-k|^1.5` with (c1,c2) = (1,1) or (1,2) [page chu p13], simulation only.
- **MacLean, Thorp, Ziemba** [page gbk p1]: errors in means against variances against covariances matter about 20:2:1 (from Chopra-Ziemba 1993). Full Kelly bets are very large and risky. No out-of-sample test.
- **Out of sample on published anomalies** [page osa, Table 2] (Goncalves, Loudis, Ogden, version Feb 2025): 177 OSAP anomalies, each mixed with the market at pre-publication weights. Post-publication alpha is 5.9%/yr with ex-post weights (t 1.70) and **1.1%/yr with ex-ante weights (t 0.15)**. Mean pre-publication weight 0.62. Bayesian shrinkage gives 1.8% (t 0.25) with an empirical prior and 3.5% (t 0.81) with prior sd 1% (Table 3). Gross of cost. Combining many anomalies does give positive out-of-sample alpha.
- **Browne and Whitt; Kan and Zhou originals:** not read.
- **Verdict:** static shrinkage rule, re-estimated. Confidence: medium on the direction (shrink), low on any particular k.
- URLs: https://guofuzhou.github.io/TZ_JFE_10.pdf ; https://arxiv.org/pdf/1811.08255 ; https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf ; https://www.sfu.ca/~tswartz/papers/kelly.pdf ; https://arxiv.org/pdf/1701.02814 ; https://finance-conference.wpcarey.asu.edu/sites/default/files/2025-02/Out-of-Sample_Alphas_%282025-02-12%29_with_link.pdf

## 2. Volatility targeting
**Best measured:** it depends on the asset. It works on momentum (and BAB, ROE, profitability) and on the left tail of risk assets. It does not work as a general Sharpe improver.
- **Moreira-Muir (JF 2017)** [page mm p6, p13-15]: `f_sigma(t+1) = c/RV_t(f) x f(t+1)`, RV = last month's realised variance from daily returns, c set so that the unconditional variance matches. Market factor alpha 4.86%/yr before cost, 3.98% at 10 bp, break-even 56 bp (Table IV). Inverse volatility instead of variance: break-even 84 bp; capped at no leverage: 110 bp. In sample (c uses the full sample).
- **Cederburg, O'Doherty, Wang, Yan (JFE 2020), the main contradiction** [page cowy p2, p12]: 103 strategies. Managed beats original in 53, loses in 50. Real time: expanding window from K = 120 months, gamma = 5, sum of absolute weights capped at 5. Real-time combination against original, Sharpe difference (Table 5): MKT -0.04, SMB -0.06, HML -0.06, CMA -0.03, IA +0.02, RMW +0.13, MOM +0.44 (p 0.00), BAB +0.30 (0.00), ROE +0.36 (0.00). Lower certainty equivalent in 72 of 103. Gross of cost.
- **Harvey, Hoyle, Korgaonkar, Rattray, Sargaison, Van Hemert (JPM 2018)** [page harvey p4, p7-8]: `r_scaled(t) = r(t) x sigma_target/sigma(t-2)`, exponentially weighted daily vol, half-life 20 days, target 10%/yr. US equities 1927-2017: Sharpe 0.40 to 0.48-0.51, net the same at the reported precision (cost about 2 x 1 bp x 71% x 4.66 = 0.066%/yr for 10-day half-life). Little Sharpe effect on bonds, FX, commodities. Thinner left tail.
- **DeMiguel, Martin-Utrera, Uppal (JF 2024), the best net-of-cost result** [page dmu p9, p13, p18]: nine factors, 1967-2020, out of sample 1977-2020, expanding window with first 120 months, gamma 5. Joint weight on factor k is `a_k + b_k/sigma_t` (sigma_t = realised market volatility), with a_k, b_k >= 0, stock-level trading costs and netting inside the optimisation. **Net out-of-sample Sharpe 1.062 against 0.940 for the unmanaged multifactor portfolio** (+13%, Table II). The same paper, Panel E of Table I, one factor at a time net: MKT 0.433 managed against 0.519, SMB 0.035/0.125, RMW 0.226/0.356, UMD 0.209/0.114, BAB 0.746/0.606.
- **Barroso and Detzel (JFE 2021)** [summary]: after costs, managing single factors gives no abnormal return; market only works in high-sentiment periods.
- **Barroso and Santa-Clara (2015)** [summary]: momentum scaled by 6-month daily realised variance, Sharpe 0.53 to 0.97, 1927-2011.
- **Daniel and Moskowitz (JFE 2016)** [page dm p25-27, working-paper draft]: `w(t-1) = (1/(2 lambda)) mu(t-1)/sigma^2(t-1)`, mu from a bear-market x market-variance regression, sigma from GJR-GARCH mixed with 126-day realised. Dynamic Sharpe nearly twice static momentum; 1.18 pooled across markets. Spanning alpha over constant volatility 7.27%/yr (t 6.86). Forecasts fitted on the full sample; gross.
- **Verdict:** dynamic. Confidence: high for momentum and tail risk, low for "raises Sharpe" in general.
- URLs: https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf ; https://www.lehigh.edu/~xuy219/research/COWY.pdf ; https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf ; https://lbsresearch.london.edu/id/eprint/3716/1/The%20Journal%20of%20Finance%20-%202024%20-%20DeMIGUEL%20-%20A%20Multifactor%20Perspective%20on%20Volatility%E2%80%90Managed%20Portfolios.pdf ; https://business.columbia.edu/sites/default/files-efs/pubfiles/4607/mom11.pdf

## 3. Stop-loss and drawdown control
**Best measured:** a stop adds only when returns trend; otherwise it costs.
- **Kaminski and Lo (JFM 18, 2014)** [summary]: under a random walk a 0/1 stop always lowers expected return; with momentum it can add. Monthly US data 1950-2004, +50 to +100 bp/month during stopped-out periods.
- **Lo and Remorov (JFM 34, 2017)** [summary]: with costs, outperformance needs high serial correlation; risk falls, not much.
- **Han, Zhou, Zhu** [page hzz p2-5, Oct 2014 draft]: sell a winner (cover a loser) that moves 10% from the month-start price, hold T-bills to month end. US stocks Jan 1926-Dec 2013. Equal-weighted momentum: mean 0.99% to 1.69%/month, worst month -49.79% to -11.36%, monthly Sharpe 0.165 to 0.369. **Gross**: turnover rises about 40% and 30-32% of positions stop each month (Table 3). Fill at the stop level is assumed where the path crosses it.
- **Grossman-Zhou (1993)** [summary; formula not read]: risky exposure proportional to the surplus `W - alpha x M` (M = running peak). One study with proportional costs says it can turn expected return negative [summary].
- **Dai et al.:** not found.
- **Verdict:** dynamic. Confidence low to medium; no post-publication net test was found.
- URL: https://forum.valuepickr.com/uploads/short-url/pZjwmAYhGmHwiZhz9LPbZW5yR6r.pdf (third-party copy)

## 4. Trade or wait under costs
**Best measured:** with proportional costs, a no-trade band (buy/hold spread). With quadratic impact, partial adjustment toward an aim.
- **Novy-Marx and Velikov** [page nmv p24-25, Aug 2015 draft]: enter at the top 10%, keep until out of the top 20% (mid turnover) or 50% (high turnover). Momentum, July 1973-Dec 2012: gross 0.77%/month, cost 0.26, **net 0.51**, against 0.31 (cheap stocks only) and 0.37 (staggered quarterly). Net alpha 0.33, t 8.81. 23 anomalies; high-turnover ones mostly stay negative.
- **Chen and Velikov** [page cv p16]: the same band (example 20/40), cites Novy-Marx-Velikov that it beats other industry rules.
- **Garleanu and Pedersen (JF 2013)** [page gp]: `x_t = x_(t-1) + (a/lambda)(aim_t - x_(t-1))`, rate a/lambda < 1, the aim weighting slow signals more. 15 commodity futures 1996-01-01 to 2009-01-23, predictors fitted in sample (5-day, 1-year, 5-year; coefficients 10.32, 122.34, -205.59). Net Sharpe 0.58 dynamic, 0.46 best static partial rule, negative (-9.84) for full rebalancing (Table II). Quadratic costs, so not the right model for a small order paying a fee and a spread.
- **Band width, small cost** [page ms eq 17, ug eq 3.26]: half-width grows as the cube root of the cost: `pi± = mu/(gamma s^2) ± (3/(4 gamma) pi*^2 (1-pi*)^2)^(1/3) eps^(1/3)` (Guasoni and Muhle-Karbe; eps = proportional cost). Theory only.
- **Davis-Norman (1990):** original not read.
- **Contradiction:** none found for proportional costs. The band widths above are optimised or picked on the same history.
- **Verdict:** dynamic (state-dependent), static parameters. Confidence: high.
- URLs: https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf ; https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf ; https://research-api.cbs.dk/ws/portalfiles/portal/60191441/lasse_heje_pedersen_et_al_dynamic_trading_acceptedmanuscript.pdf ; https://arxiv.org/pdf/1103.4934 ; https://arxiv.org/pdf/1207.7330

## 5. Combining signals
**Best measured:** equal weights, or shrink toward them; then net the trades.
- **Timmermann, handbook chapter** [page timm, section 7.1]: simple equal-weight combinations are hard to beat; shrinking estimated weights toward equal helps. Bates-Granger optimal weights lose to estimation error (the "combination puzzle"; Wang, Hyndman, Li, Kang review arXiv 2205.04216 section 2.6).
- **Rapach, Strauss, Zhou (RFS 23, 2010)** [summary; paper not read]: the mean of univariate equity-premium forecasts has positive out-of-sample R^2.
- **Contradiction** [page, Thomadakis 2016, MPRA 71589]: out of sample 1985-2012, combinations of multivariate models give negative utility gains and insignificant R^2 (Table 7).
- **Chen and Velikov** [page cv p2-4, FEDS 2020 version]: 120 anomalies, average expected net return 8 bp/month after effective spreads and post-publication, strongest 10-20 bp, before price impact and short fees. Published JFQA 2023: 204 anomalies, 4 bp; combinations about 20 bp net [summary].
- **DeMiguel, Martin-Utrera, Nogales, Uppal (RFS 33, 2020)** [summary]: trade netting raises the jointly significant characteristics from 6 to 15. No out-of-sample Sharpe read.
- **Verdict:** static. Confidence: high for "equal weight is a hard benchmark".
- URLs: https://rady.ucsd.edu/_files/faculty-research/timmermann/forecast-combinations.pdf ; https://arxiv.org/pdf/2205.04216 ; https://mpra.ub.uni-muenchen.de/71589/1/MPRA_paper_71589.pdf

## 6. Allocating among strategies
**Best measured:** 1/N is the benchmark to beat; the only large positive claim above it for strategy returns is factor momentum.
- **DeMiguel, Garlappi, Uppal (RFS 2009)** [summary; original refused]: 14 models, 7 data sets, none consistently beats 1/N; estimation window needed about 3000 months for 25 assets, 6000 for 50.
- **Kirby and Ostdiek (JFQA 2012)** [summary]: volatility timing and reward-to-risk timing beat 1/N net of high costs. **Contradicted** [page rev]: reward-to-risk timing Sharpe 0.1445 against 1/N 0.1736 on the industry data.
- **Kan, Wang, Zhou (2022):** [summary only].
- **Gupta and Kelly (JPM 2019)** [page fme p7-8, net exhibit]: 65 factors. Signal `s = factor return over (t-j, t) / annualised factor vol` (3 years for j<12, else 10 years), capped at ±2; long the factors with s>0, short the rest. One-month version: 12.0%/yr, Sharpe 0.84; equal-weighted raw factors 1.07; alpha over them 10.3% (t 4.6). **Net at 10 bp per unit of turnover: 1-12 version 0.63 against 0.70 gross.** So it adds to 1/N; alone it does not beat it.
- **Ehsani and Linnainmaa (JF 2022)** [summary]: a factor earns about 51-53 bp/month after a winning year, 1-6 bp after a losing one (t 4.67 in the 2019 version).
- **Arnott, Clements, Kalesnik, Linnainmaa (RFS 2023)** [summary]: cross-sectional factor momentum, 51 factors 1963-2016, subsumes industry momentum.
- **Haddad, Kozak, Santosh (RFS 2020)** [summary]: factor timing from principal components, pure timing Sharpe 0.71.
- **Contradictions:** Asness, Chandra, Ilmanen, Israel (JPM 2017) [page ct2 summary page]: value-spread timing is weak once value is already in the mix. One study: only 22-27% of factors show strong continuation and factor momentum does not beat long-only [summary].
- **Verdict:** static 1/N (or risk-weighted) core; momentum tilt is dynamic. Confidence: medium.
- URLs: https://www.aqr.com/-/media/AQR/Documents/Insights/Journal-Article/Factor-Momentum-Everywhere-JPM-Quant-19.pdf ; https://arxiv.org/pdf/1811.08255

## 7. Memory: refit frequency and forgetting
**Best measured:** no single window wins. Pool across windows, or keep some pre-break data.
- **Pesaran and Timmermann (J. Econometrics 137, 2007)** [page pt, conclusion and simulation results, Jan 2006 version]: it is generally better to include some pre-break data; cross-validation or pooling across windows is more robust than estimating a break date; weighting by a break pre-test does "distinctly worse" for mean breaks. Simulations.
- **Inoue, Jin, Rossi (J. Econometrics 196, 2017)** [page ijr p20]: choose the rolling window that minimises estimated quadratic loss; US output-growth RMSFE improves 1.3 to 7.7%; inflation barely beats a fixed window.
- **Goulding, Harvey, Mazzoleni (FAJ 2024, "Breaking bad trends"), dynamic trend speed** [page bbt p8, p13]: states from the signs of 12- and 2-month returns. Bull: long; Bear: short; Correction/Rebound: blend with weight on fast
  `a_Co = 1/2 (1 - (1/C) AVG[r|Co]/AVG[r^2|Co])`, `a_Re = 1/2 (1 + (1/C) AVG[r|Re]/AVG[r^2|Re])`,
  `C = FREQ[Bu|Bu or Be] AVG[r|Bu]/AVG[r^2|Bu or Be] - FREQ[Be|Bu or Be] AVG[r|Be]/AVG[r^2|Bu or Be]`,
  all averages over months before m (expanding). 43 futures 1990-2022: static 12-month trend about 6.4%/yr at 10% vol, only 0.3% in 2009-2019; dynamic 3.4% in 2009-2019. Gross; the authors say it stays ahead for costs below 29 bp (p14).
- **Contradiction:** the dynamic gain is concentrated in the period that motivated the paper; no later test found.
- **Lab's own evidence** (docs/methods/adaptive_policy.md): the hourly dynamic-static gap of +12.7 bp/day falls to +1.5 at average-price fills.
- **Pettenuzzo:** not searched. No large rolling-against-expanding comparison on anomaly returns was found.
- **Verdict:** pooled or expanding. Confidence: low.
- URLs: https://rady.ucsd.edu/_files/faculty-research/timmermann/estimation-window.pdf ; https://econ-papers.upf.edu/papers/1435.pdf ; https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf

## 8. When to retire a strategy
**Best measured:** none. The evidence says rules based on recent underperformance do not help.
- **Goyal and Wahal (JF 2008)** [summary]: plan sponsors hired after +13.8% prior excess return; after hiring about zero; keeping the fired managers would have done about as well.
- **Cornell, Hsu, Nanigian (JPM 2017)** [summary]: firing recent underperformers removes those most likely to outperform next.
- **Bailey and Lopez de Prado (J. Risk 2015), triple penance** [summary]: under i.i.d. normal returns recovery takes about 3 times as long as the drawdown formed (less with serial correlation); `MaxDD = (z s)^2/(4 mu)`, `TuW = (z s/mu)^2` (z = confidence quantile, s and mu per period). Theory.
- **CUSUM (Page; Philips, Yashchin, Stein 2003)** [summary]: detects a manager flat against benchmark in about 40 months at a chosen false-alarm rate; faster for negative performance. Detection, not a test of whether retiring pays.
- **Harvey and Liu, "Rethinking performance evaluation"** [summary]: pooling alphas across funds (random effects) beats one-by-one OLS out of sample.
- **Verdict:** open. Confidence low. This is the gap most worth a head-to-head test.

## 9. Haircut of a backtest
**Best measured:** expect about half after publication on broad universes, much less on large liquid stocks, and nearly nothing for weak Sharpes.
- **McLean and Pontiff (JF 2016)** [page mclean p1, p3]: 97 predictors, returns 26% lower out of sample before publication, 58% lower after. Gross.
- **Falck, Rej, Thesmar (arXiv 2105.01380)** [page falck p2, p16 Table 3]: 72 anomalies, Sharpe down about one half after publication. Median ratio of later to in-sample Sharpe: CRSP 0.55, Russell 3000 0.20, Russell 1000 0.17, non-US mean 0.11 raw, about 0.4 once adjusted for pool size (p15). The ratio is later Sharpe over in-sample Sharpe. Publication year explains 30% of the variance of the decay, overfitting proxies another 15%.
- **Chen and Zimmermann, contradiction** [page cz p2]: 156 predictors, publication-bias-adjusted returns only 12% below in-sample. So most of the decline is not selection; it is arbitrage or change.
- **Harvey and Liu (JPM 2015)** [page hl p8, journal p19]: the flat 50% rule is wrong; haircut above 50% for annual Sharpe below 0.4, at most 25% above 1.0. Depends on the assumed number of trials.
- **Suhonen, Lennkh, Perez (2017)** [summary]: 215 alternative-beta indices, median Sharpe 1.20 in backtest, 0.31 live.
- **Wiecki et al. (2016)** [page wiecki p1, third-party copy]: 888 algorithms, in-sample Sharpe explains out-of-sample with R^2 < 0.025; volatility and drawdown carry over better.
- **Verdict:** static multiplier by universe and Sharpe. Confidence: high on "large haircut", medium on its size.
- URLs: https://www.gwern.net/doc/economics/2016-mclean.pdf ; https://arxiv.org/pdf/2105.01380 ; https://www.federalreserve.gov/econres/feds/files/2018033pap.pdf ; https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF ; https://c.mql5.com/forextsd/forum/208/All%20that%20Glitters%20Is%20Not%20Gold%20-%20Comparing%20Backtest%20and%20Out-of-Sample%20Performance%20on%20a%20Large%20Cohort%20of%20Trading%20Algorithms.pdf

## 10. Execution for a small order
**Best measured:** no universal winner. In US retail stocks, limit orders cost less including non-fills; on a liquid crypto perpetual, a passive order at the touch that fills is adversely selected.
- **Anand, Samadi, Sokobin, Venkataraman, "Retail limit orders"** [summary; the abstract page was summarised by the fetch tool]: 19 US brokers; limit orders 25.5% of orders, lower cost than marketable ones (one summary says about 10 bp by implementation shortfall, May 2020).
- **Linnainmaa (JF 2010), contradiction in spirit** [summary]: limit orders' adverse selection explains much of retail investors' poor short-run results (Finland).
- **Albers, Cucuringu, Howison, Shestopaloff (arXiv 2502.18625)** [page albers p1, p3]: live experiment on Binance BTC perpetual, 232,897 minimum-size maker orders over one week: fill probability and return after fill are negatively correlated; naive making loses. One week, one contract.
- **Lab's own** (quoted in docs/methods/adaptive_policy.md and docs/reviews/dynamic_strategy_20261222.md; not re-checked against R700/R702): price moves 1.4-2.6 bp against a resting order one second after fill, against 0.2-1.3 bp of half-spread.
- **Verdict:** state-dependent. Confidence: medium, market-specific.
- URLs: https://scholar.smu.edu/business_finance_research/261 ; https://arxiv.org/pdf/2502.18625

## 11. Regime switching
**Best measured:** a statistical jump model (a penalty per switch) beats a hidden Markov model and buy-and-hold for drawdown and Sharpe, long/cash.
- **Shu, Yu, Mulvey (arXiv 2402.05272)** [page regime Table 4]: 1990-2023, 0/1 index or T-bill, 10 bp one way, one-day delay, jump penalty chosen by time-series cross-validation on the strategy's Sharpe. Sharpe buy-and-hold / HMM / jump: S&P 500 0.48/0.54/0.68; DAX 0.30/0.35/0.44; Nikkei 0.12/0.19/0.31. Max drawdown S&P -55.2/-28.9/-26.6%. Turnover 141% (HMM), 44% (jump).
- **Nystrup, Boyd, Lindstrom, Madsen (MPC with HMM)** [page nydd p16-20]: daily indices 1997-2016, 2 states, forgetting with effective memory 130 days, 10 bp costs: Sharpe 0.97 long-only and 1.01 long-short against 0.51 fixed mix and 0.52 1/N, turnover 2.93/yr. Model choices (memory, states, risk aversion) compared on the same test years.
- **Ang and Bekaert:** not read.
- **Contradiction:** the lab's own R233 null (not re-read here); in Shu et al. the HMM's edge over buy-and-hold is small and delay-sensitive (p13).
- **Verdict:** dynamic. Confidence low to medium: recent, few indices, authors' own method.
- URLs: https://arxiv.org/pdf/2402.05272 ; https://backend.orbit.dtu.dk/ws/files/149812772/Multi_Period_Portfolio_Selection_with_Drawdown_Control.pdf

---

## Final table

| Decision | Best measured rule | Formula | Who | Out-of-sample evidence | Static / dynamic | What would overturn it |
|---|---|---|---|---|---|---|
| 1 Size | Shrink toward the dumb weight | `(1-d) w_1/N + d w_est`, `d = p1/(p1+p2)` | Tu-Zhou 2011 | Simulations and data sets; review finds it does not dominate 1/N. OSAP: ex-ante weights give alpha 1.1%, t 0.15 (gross) | Static rule, re-estimated | A fixed fraction doing as well after publication |
| 2 Vol target | Manage jointly, net of cost; alone only for momentum and tail | `w_k = a_k + b_k/sigma_t`, a,b >= 0 | DeMiguel, Martin-Utrera, Uppal 2024 | Net Sharpe 1.062 vs 0.940, 1977-2020 | Dynamic | Cederburg et al.: 53 wins vs 50 losses one by one |
| 3 Stops | Only on trending books | exit at -10% from month start | Han-Zhou-Zhu; Kaminski-Lo | Sharpe (monthly) 0.165 to 0.369, gross, 1926-2013 | Dynamic | Net of turnover and gap fills; no serial correlation |
| 4 Trade or wait | No-trade band | enter top 10%, exit below top 20% or 50% | Novy-Marx-Velikov | Momentum net 0.51%/month vs 0.31-0.37, 1973-2012 | Dynamic state, static widths | Widths picked on the same data failing later |
| 5 Combine | Equal weights, net the trades | `f = mean(f_i)` | Timmermann; Rapach et al. | Hard to beat; Chen-Velikov combos about 20 bp net [summary] | Static | Estimated weights winning after publication, net |
| 6 Allocate | 1/N core, small factor-momentum tilt | sign or z of past 1-12 month return, cap ±2 | DeMiguel et al.; Gupta-Kelly | 1/N unbeaten in 14 models [summary]; TSFM net 0.63 vs raw 1/N 1.07 gross | Static core | Factor momentum vanishing after 2019 |
| 7 Memory | Pool windows, keep pre-break data | average over windows; cross-validate | Pesaran-Timmermann; Goulding et al. | Mostly simulations; trend speed 3.4% vs 0.3%, 2009-2019, gross | Dynamic | A large comparison on strategy returns favouring one window |
| 8 Retire | Do not fire on recent returns | none validated (CUSUM is detection) | Goyal-Wahal | Fired do as well as hired [summary] | Open | A CUSUM or drawdown rule that raises later net return |
| 9 Haircut | About half; more on large caps | later SR = 0.55 x IS (CRSP), 0.17-0.20 large caps | McLean-Pontiff; Falck et al. | -58% returns after publication | Static | Chen-Zimmermann: selection is only 12% |
| 10 Execution | Depends on the market | none | Anand et al.; Albers et al. | Limit cheaper in US retail [summary]; adverse selection on BTC perp | State-dependent | Own fills by coin and hour |
| 11 Regimes | Jump model, long/cash | state path with a penalty per switch | Shu-Yu-Mulvey | S&P Sharpe 0.68 vs 0.48, 10 bp, 1990-2023 | Dynamic | Live years after 2023; other penalty selection |

---

## Head-to-head on Open Source Asset Pricing monthly long-short returns

**Check the data first.** Goncalves et al. (August 2024 release) report 212 predictor signals of which **179 have monthly long-short returns** [page osa p11]. The lab's copy was not opened.

**Two limits.** (a) The returns are gross, so a cost per unit of turnover must be assumed or taken from Chen-Velikov; portfolio-level turnover of the underlying stocks is not in a return series, so only the cost of switching between predictors can be charged. (b) Each rule was published having seen most of 1926-2025. Under lab rule 19 only the years after the rule's own publication are fresh (vol managing 2017, Tu-Zhou 2011, factor momentum 2019, dynamic speed 2024), and each predictor only counts from the month after it was published if the test is meant to be tradable.

| Test | Published parameters | Fit for OSAP monthly |
|---|---|---|
| 1/N of live predictors (benchmark) | equal weight | direct |
| Tu-Zhou mix of 1/N and ML | eq 7 and Proposition 2, T > N+4, gamma as in paper (not extracted: check) | only on small groups of predictors |
| Market-plus-one-predictor weight | pre-publication weight, expanding, or 5-year rolling; priors sd 0.1, 1, 5, 6.3% (Goncalves) | direct (needs the market return) |
| Volatility managing (Moreira-Muir) | `c/RV(t-1)`, RV from daily returns in the month | needs daily; a monthly-only proxy is a **deviation** |
| Real-time combination (Cederburg) | K = 120 expanding, gamma 5, sum abs weights <= 5, and L <= 1 | same proxy problem |
| Harvey | half-life 20 days, lag 2 days, target 10% | needs daily |
| Barroso-Santa-Clara | 6 months of daily realised variance [summary] | needs daily |
| DeMiguel conditional | `a + b/sigma_mkt`, a,b >= 0, 120 months first, gamma 5 | direct with market daily vol; costs not reproducible |
| Gupta-Kelly TSFM | lookbacks 1 and 12 months (also 1-12), vol 3 y if j<12 else 10 y, cap ±2, 10 bp per unit turnover | direct |
| Ehsani-Linnainmaa | sign of the past 12-month return | direct |
| Dynamic speed (Goulding) | 2 and 12 months (1 and 12 as robustness), equations 8-10 above, expanding | direct; applied to factors instead of futures is a transfer |
| Kirby-Ostdiek timing | weights proportional to 1/var^eta (eta values not read: get the paper) | direct once eta is read |
| Haircut shrinkage | 26% / 58% (McLean-Pontiff), 0.55 (Falck), 12% (Chen-Zimmermann), Harvey-Liu by Sharpe | direct, the cleanest test here |
| Retirement | CUSUM at a set false-alarm rate; trailing-3-year negative (Goyal-Wahal horizon, not verified); triple-penance MaxDD and TuW | direct; parameters for CUSUM not read |
| Stop-loss | -10% within month | **not reproducible** (needs stock daily prices); a predictor-level monthly stop is a new rule |
| Jump model | penalty by time-series CV, one-day lag | needs daily features; monthly is a deviation |
| No-trade band | 10/20, 10/50, 20/40 percentiles | needs stock-level signals, not the return series |

## Not read (refused or not found)
NBER (403), SSRN, Baker-McHale, Kan-Zhou original, DeMiguel-Garlappi-Uppal original, Kaminski-Lo, Lo-Remorov, Grossman-Zhou, Davis-Norman, triple penance, Rapach-Strauss-Zhou, Haddad-Kozak-Santosh, Arnott et al., Barroso-Detzel, Goyal-Wahal, Ang-Bekaert. Nothing about them above is better than [summary].
