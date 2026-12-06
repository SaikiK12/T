# Reading round, 2026-12-04: limits of arbitrage, microstructure, behavioural limits, and what they say to a EUR 2-10k perp account

- **Asked by the owner (2026-12-04):** deep reading of the target books and papers on the list, legal copies only, with
  page cites, short quotes, the mechanism that bears on a EUR 2-10k account on crypto and stock perps, the condition
  under which it holds, and a falsifiable test not yet run. End with up to 8 ranked tests.
- **Not repeated** (read in `docs/reviews/reading_chain_20261203.md` and `research/intake/futures_reading_20261203.md`):
  Carver, Thorp, Lopez de Prado pitfalls 3-10, ESL/CASI, Kan-Zhou, Brunnermeier-Pedersen, He-Manela-Ross-von Wachter,
  Nagel, Ilmanen CFA-RF monograph pp. 62-63, 124-132, 149-150, Albers et al., Gueant et al., Lo-MacKinlay-Zhang w6257,
  Cont-Kukanov-Stoikov, Bouchaud "Price Impact", Toth et al., Donier-Bonart, Lehalle-Mounjid (`library_20261119/micro.md`).
- **What this is not.** No source model here is demonstrated alpha. Targeted reads, not whole books. Nothing registered,
  frozen, traded or downloaded beyond the PDFs named below. The three "checks I ran" in section 3 are descriptive, on
  data the lab has already seen, and decide nothing.
- **Scratch.** PDFs and text extracts are in `/projects/sandbox/.rd_work/` (outside the repo, not tracked). The only repo
  change is this file.

## 0. Bottom line

1. **Most of the target list is not legally readable.** Chan's books, Harris's *Trading and Exchanges*, Lo's *Adaptive
   Markets*, Ilmanen's *Expected Returns*, Cartea-Jaimungal-Penalva, Lehalle-Laruelle and Bouchaud et al.'s *Trades,
   Quotes and Prices* have no free author or publisher copy. I used the free neighbours named in section 1 and say which.
2. **The sources bear mostly on the carry book (A1, Kraken + Hyperliquid), not on the weekend stock-perp fade (B).** For B
   the useful result is negative: two natural refinements (sigma-normalised signal, sign split) are not supported by the
   committed R462 events (section 3a).
3. **One untouched assumption stands out.** The "identity guard" (30-day daily-return correlation >= 0.9) is copied
   unchanged into every carry lane and has never been ablated. Lo-MacKinlay (1988, section 5) gives the mechanism by
   which stale closes on a thin leg lower measured correlation; my simulation (section 3c) puts a thin leg with 2 h of
   average staleness at 0.92 and 4 h at 0.83 when the true correlation is 1. The v2 engine (R525 on) lets a close be up
   to a day stale (section 3c); the frozen v1 engine does not. The thin coins are where 97% of A1's return comes from
   (`docs/strategies/STRATEGY_BOOK.md`, A1). This is test T1.
4. **Harris's three arbitrage execution modes map onto R498 and R513, and R498 already does the hedge-on-fill accounting
   for Gate/Binance.** The Kraken + Hyperliquid pair has no hedge-on-fill measurement ("Hyperliquid and Aster legs are
   not measured", `experiments/passive_kraken_fwd/PREREG.md:54`). This is test T2.
5. **Shleifer-Vishny and Gromb-Vayanos predict a sign for the book's fire-sale risk** (continuation after a shock, not
   reversion), against the lab's measured lag-1 autocorrelation of -0.31 to -0.64. The lab has not conditioned on shock
   size. This is test T5.
6. Ranked list of 8 tests in section 5. Each is small. None is a new alpha source; most sharpen E (cost) and J (jump)
   of the stake decision.

## 1. Access ledger

| Target | Accessed? | What I used (version) | Scope read |
|---|---|---|---|
| Chan, *Algorithmic Trading* / *Quantitative Trading* | **No** | Publisher chapter preview returned 403; Chan's blog front page is a promotion for a GenAI book. Search also surfaced pirated copies (e-bookshelf, a private NAS, Scribd/Studocu uploads): not opened. | nothing |
| Harris, *Trading and Exchanges* (OUP 2003) | **No** (book) | Free substitute, a different book: Harris, *Trading and Electronic Markets*, [CFA Institute Research Foundation 2015](https://www.cfainstitute.org/sites/default/files/-/media/documents/book/rf-publication/2015/rf-v2015-n4-1-pdf.pdf), 94 pp. | ch. 2 on dealers and arbitrageurs (printed pp. 16-21), ch. 3 in full (pp. 22-25), ch. 5 on electronic dealers and arbitrageurs (pp. 40-43); the rest of ch. 2 (value, news and parasitic traders) and chs. 4, 6, 7 not read |
| Lo, *Adaptive Markets* (2017) | **No** (book) | [Lo, JIC 2005](https://web.mit.edu/Alo/www/Papers/JIC2005_Final.pdf) (author site); [Lo-MacKinlay 1988, NBER w2168](https://www.nber.org/system/files/working_papers/w2168/w2168.pdf); [Lo-MacKinlay 1990, NBER w2977](https://www.nber.org/system/files/working_papers/w2977/w2977.pdf) | AMH article pp. 33-36; LM88 §2, §5 and Tables text; LM90 abstract, §1-3 (pp. 1-8) |
| Lo-MacKinlay 1990 "Econometric analysis of nonsynchronous trading" | Fetched, **not read** | Wharton Rodney White Center scan: image-only (CCITT), no text layer, no OCR here | none |
| Pedersen, *Efficiently Inefficient* | **Intro only** | [Princeton UP free chapter](https://assets.press.princeton.edu/chapters/i10441.pdf), Introduction, 16 pp. | Introduction in full. Chapters 2+ not accessible. The Gârleanu-Pedersen JF paper of the same title is a different work; fetched, unread |
| Ilmanen, *Expected Returns* (Wiley 2011) / carry papers | **Partly** | CFA-RF monograph already read by the futures round. New: Ilmanen, Israel, Lee, Moskowitz, Thapar, [JOIM 2021 "How do factor premia vary over time?"](https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JOIM_How-Do-Factor-Premia-Vary-Over-Time.pdf) (AQR-hosted) | abstract and introduction (JOIM pp. 15-17); §2-5 not read. AQR's free excerpt of *Investing Amid Low Expected Returns*: fetched, not read |
| Asness-Moskowitz-Pedersen, "Value and Momentum Everywhere" | **Yes** | [CBS accepted manuscript, JF 2013](https://research-api.cbs.dk/ws/portalfiles/portal/44523827/lasse_heje_pedersen_value_and_momentum_postprint.pdf), 73 pp. (the Stern URL redirected) | §I.B-D, §III.B, §V text on Table VII; tables, Internet Appendix not read |
| Gromb-Vayanos, limits of arbitrage | **Yes** | [LSE author copy, 16 Apr 2010](https://personal.lse.ac.uk/vayanos/Papers/LOAST_ARFE10.pdf), Ann. Rev. Fin. Econ. 2 | §1-3.5 (pp. 1-20); §3.6, §4 not read |
| Shleifer-Vishny 1997 | **Yes, with a caveat** | JSTOR-pagination scan hosted on a McMaster faculty page (not NBER, SSRN or an author site); the NBER w5167 PDF has a garbled text layer and could not be used to cross-check. Abstract and first page match [NBER w5167](https://www.nber.org/papers/w5167). Treat quotes as unverified against the open version. | pp. 35-53 (all but footnotes) |
| Duffie, *Dynamic Asset Pricing* | Skipped, as asked | | |
| Cartea-Jaimungal-Penalva | **No** (book) | Jaimungal et al., [76-slide "An Introduction to Algorithmic Trading", Rio 2013](https://utstat.utoronto.ca/sjaimung/courses/sta4505/notes/2014/AlgoMiniCourse_RiO_2013.pdf) (author site; the 2015 mirror returned 403) | slides 11-13, 22-25, 41-44, 62-64, 70; slides on optimal liquidation (45-60) skimmed titles only |
| Lehalle-Laruelle | **No** (book) | Lehalle's IPAM lecture decks ([2/3](https://helper.ipam.ucla.edu/publications/FMWS2/FMWS2_12703.pdf), [1/3](https://helper.ipam.ucla.edu/publications/FMWS2/FMWS2_12691.pdf)) | deck 2/3 slide titles and slides 31, 52-59; deck 1/3 slide titles only |
| Barberis-Thaler (behavioural limits) | **Yes** | [NBER w9222](https://www.nber.org/system/files/working_papers/w9222/w9222.pdf), 78 pp. The text layer is a glyph-ID cipher; I decoded it (map in my scratch) and read the decoded text | §2 limits to arbitrage (PDF pp. 5-8), §5.1-5.2 momentum models (PDF pp. 40-42); rest not read |
| *Advances in Financial Machine Learning* errata | **No errata found** | Searches return only reader code repos. Wiley's bonus PDF (218 pp. of tables, equations, snippets) fetched, not reviewed | nothing |
| Bouchaud et al., *Trades, Quotes and Prices* | **No** (book) | arXiv papers from the same programme: [Eisler-Bouchaud-Kockelkoren 0904.0900v3](https://arxiv.org/abs/0904.0900), [Bouchaud-Kockelkoren-Potters cond-mat/0406224v2](https://arxiv.org/abs/cond-mat/0406224), [Lillo-Farmer cond-mat/0311053v2](https://arxiv.org/abs/cond-mat/0311053) | EBK abstract, §5-6, §8; BKP abstract and the critical-line passage (p. 9); Lillo-Farmer abstract and introduction |

## 2. Cards

Page numbers are printed pages unless "PDF p." is given. Quotes are under 25 words.

### 2.1 Shleifer-Vishny (1997), JF 52(1)

- **Mechanism.** Arbitrage capital comes from outside investors who judge the arbitrageur by past returns
  ("performance based arbitrage"). When the mispricing deepens, the arbitrageur loses money and capital, so the trade
  shrinks when it is best. "arbitrageurs can become most constrained when they have the best opportunities" (p. 37).
- **Equation/result.** Fully invested arbitrageurs, shock deepens at t = 2, a > 1: dp2/dS < -1, "prices fall more than
  one for one with the noise trader shock" (Prop. 4, p. 46). Numerical case on p. 44: V = 1, F1 = 0.2, a = 1.2, S1 = 0.3,
  S2 = 0.4 gives q* = 0.35; below it arbitrageurs are fully invested, and "Arbitrageurs bail out of the market when
  opportunities are the best" (p. 45).
- **Second result (pp. 50-51).** If alpha is proportional to volatility, "the volatility of the market does not matter for
  the attractiveness of entry" (p. 50), but alpha does not scale when fundamental risk is part of volatility, and
  "idiosyncratic volatility probably matters more, since it cannot be hedged" (p. 51). Young funds are the most
  return-sensitive (p. 47).
- **Condition.** Capital is delegated and withdrawable. Arbitrageurs are specialised and not diversified. The shock is
  deep enough that they are already fully invested. A self-funded trader is outside the model.
- **Bearing on the account.** A EUR 2-10k account is self-funded, so it does not suffer the withdrawal. It trades
  against venues and crowds that do (Ethena-type capital, market makers). The model says the gap is widest exactly when
  the crowd shrinks, and that the book's mark-to-market on the legs is worst then. That is the J input.
- **Check against the record.** R488 tested USDe supply against next-week funding (NULL). I ran the first stage SV needs
  (section 3b): supply growth follows funding. The second stage (compression) is not detectable in R488.
- **Test.** T5 (shock continuation) and T3 (risk-weighted slots, from p. 50).

### 2.2 Gromb-Vayanos (2010), Ann. Rev. Fin. Econ. 2

- **Mechanism and equation.** With a demand shock u absorbed by risk-averse arbitrageurs who hedge A with B,
  p_A = d_A + alpha * sigma_A^2 * (1 - rho^2) * u (eq. 7, p. 9). Price impact scales with the unhedgeable variance.
  "assets with higher idiosyncratic risk and fewer substitutes are more sensitive to demand shocks" (p. 10). Non-
  fundamental risk lowers the legs' price correlation to rho / sqrt(1 + alpha^2 * sigma_A^2 * (1 - rho^2)^2 * sigma_u^2)
  (eq. 11, p. 12). A short-selling cost c adds to the price only when u > 0 (eq. 13, p. 14). With riskless margins,
  "can enforce the law of one price if their wealth W1 is large relative to the demand shock" (eq. 17, W1 >= 2|u|*eps,
  p. 17), and margins rise with volatility eps.
- **Condition.** Competitive, exponential-utility arbitrageurs. Wealth-independent risk aversion until margins bind (§3.4).
  Amplification needs arbitrageurs to hold a position from before and the outsiders' demand to be elastic (p. 18).
- **Bearing on the account.** (i) For the carry book: the gap a pair can sustain grows with the residual variance of the
  hedge, so a correlation guard that removes the low-correlation pairs removes the pairs where this model says the gap is
  largest. The guard (0.9, 30 days) is a design choice that was never varied. (ii) Eq. 11 says measured correlation is
  itself lowered by non-fundamental risk, so a pair can fail the guard for the same reason it pays. (iii) For B: eq. 13
  predicts an asymmetric correction, with the side that needs a short sale of the underlying corrected less.
- **Tests.** T1 (guard threshold), T3 (weights on residual variance), T4 (sign asymmetry in the weekend fade).

### 2.3 Barberis-Thaler (2002), NBER w9222

- **Mechanism.** Behavioural finance needs limits to arbitrage: "strategies designed to correct the mispricing can be both
  risky and costly" (p. 4). The three costs are fundamental risk, noise-trader risk, and implementation cost, where
  lending fees "range between 10 and 15 basis points" for most stocks (PDF p. 7).
- **Momentum models (PDF pp. 40-42).** In Hong-Stein-type diffusion, "momentum effect should therefore be more prominent
  there" (small, low-coverage firms), and among low-coverage firms "momentum is almost entirely driven by prior losers
  continuing to lose" (PDF p. 42).
- **Condition.** Information diffuses slowly in the cross-section, and bad news is diffused more slowly than good.
- **Bearing on the account.** The diffusion story gives a direction for the weekend stock-perp fade: low-coverage names
  and down-moves should continue rather than revert. The committed R462 events point the other way on size (section 3a).
- **Test.** None proposed; checked and not supported (section 3a). The size result belongs to the oracle mechanism the
  lab already names (thin weekend book, 30-minute EMA oracle).

### 2.4 Asness-Moskowitz-Pedersen (2013), JF 68

- **Mechanism.** Value and momentum are negatively correlated across 8 asset classes, with opposite loadings on funding
  liquidity. "funding liquidity risk is consistently negatively related to value returns and significantly positively
  related to momentum returns" (p. 20); "essentially immune to funding shocks" for the 50/50 mix (p. 22).
- **Construction.** Weights proportional to cross-sectional rank minus mean rank, scaled to one long and one short
  (eq. 1, p. 10). Signal-weighted factors "outperform simple portfolio sort spreads" (p. 11). Value is the negative of
  the past five-year return (p. 9); momentum is the 2-12 month return.
- **Time variation (Table VII text, pp. 32-33).** After 1998, value earns Sharpe 0.85 when funding liquidity worsens and
  0.28 when it improves; momentum 0.19 and 0.77. Value-momentum correlation went from -0.44 to -0.63.
- **Condition.** Monthly rebalancing on very liquid, large securities, gross of trading costs. Five-year "value" needs a
  five-year history.
- **Bearing on the account.** The carry book is itself a funding-liquidity trade. The paper says to expect its P&L to
  load on leverage cycles with a sign the lab has not measured, and a 50/50 mix with an opposite-loading sleeve to be
  immune. The lab has momentum and reversal at taker cost (M034, M117, M146, R282, R222: NULL) but no combination and no
  long-horizon "value" in crypto. The data is about 5 years and monthly power is poor (section 5, "not ranked").
- **Test.** Considered, not ranked: crypto value + momentum 50/50 with a leverage-flush state. Prior about 0.08.

### 2.5 Harris (2015), *Trading and Electronic Markets* (CFA Institute Research Foundation)

- **Mechanism 1 (arbitrageurs face adverse selection from common-factor informed traders).** When informed traders buy
  both legs, "the other leg will be difficult and expensive to fill" (p. 43; the long form is on p. 20: the buy trades
  "will be difficult and expensive to arrange"). Uninformed traders' "transaction costs are higher on the winning side
  than on the losing side" (p. 23).
- **Mechanism 2 (three execution modes, pp. 41-43).** Take both legs; rest one leg and take the other when it fills,
  which can "obtain midpoint executions, on average, in both securities" (p. 42); rest both legs, the riskiest.
- **Mechanism 3.** Electronic dealers cancel orders just before scheduled releases (p. 41), so standing orders near
  releases meet the informed.
- **Condition.** Fast hedge (the other leg must fill before prices move); informed flow on common factors.
- **Bearing on the account.** R498 is mode 2 for Gate + Binance and prices "the Binance hedge's own move" as the place
  adverse selection shows (`experiments/gatefill_fwd/PREREG.md:29`). R513/R514 measure the Kraken leg alone, with the
  other leg assumed entered at once. The stake's pair is Kraken + Hyperliquid, whose hedge-on-fill cost is unmeasured.
- **Test.** T2. Mechanism 3 gives a minor filter (skip rests across scheduled releases); R513 rests at 00:00 UTC for up to
  6 h, which mostly avoids 12:30-14:30 UTC releases, so I do not rank it.

### 2.6 Lo-MacKinlay (1988) and (1990)

- **LM88 variance ratio.** M_r(q) = sigma^2(q) / sigma^2(1) - 1 with a heteroskedasticity-robust z* (eqs. 11-12, printed
  p. 7); VR(2) = 1 + rho(1). A random walk has VR = 1 at every q; mean reversion gives VR < 1.
- **LM88 §5, non-trading.** "non-trading is assumed to cause returns to cumulate" (p. 24). With trading probability p
  per period and unit returns, the lag-j autocorrelation of an equal-weighted observed index is (1 - p)^j (eq. 33 as I
  re-derive it: the printed equation is garbled in my extract). At 10% non-trading the weekly induced autocorrelation is
  2.3%; at 50% it is 22% (pp. 26-27).
- **LM90 contrarian profit decomposition (printed p. 8, eqs. 3.4-3.9).** For weights w_i = -(1/N)(R_i,t-k - R_m,t-k),
  E[pi_t(k)] = C_k + O_k - sigma^2(mu), a cross-autocovariance term, an own-autocovariance term, and a constant. "Even if
  returns on individual securities are temporally independent, portfolio strategies that attempt to exploit return
  reversals may still earn positive expected profits" (abstract).
- **Condition.** Weekly equity data, covariance-stationary returns.
- **Bearing on the account.** (i) The same cumulation mechanism applies to a single thin leg measured against a liquid
  twin, which is what the identity guard does. My arithmetic: with Bernoulli trading probability p, the contemporaneous
  correlation of the cumulated thin-leg return with the twin is p times the true correlation (p. 24's model), and
  sqrt(p) times it if only trading days are kept. My simulation reproduces both (section 3c). (ii) The decomposition says
  a book's reversal or lead-lag profit may come from cross-autocovariance, not own reversal. Lead-lag was run at taker
  cost (M033, M142, R219: gross 35 bp/day against 370 bp cost) and is cost-killed, so the decomposition adds nothing
  there.
- **Tests.** T1 (de-staled guard), T8 (variance ratio of the book's own multi-week P&L).

### 2.7 Lillo-Farmer (2004), Bouchaud-Kockelkoren-Potters (2004), Eisler-Bouchaud-Kockelkoren (2010)

- **Mechanism.** Signs of market orders have long memory: autocorrelation decays as tau^(-0.6), Hurst about 0.7, "the
  signs of future orders are quite predictable from the signs of past orders" (Lillo-Farmer, abstract). Price stays
  diffusive because liquidity moves against the flow. BKP: if sign correlation decays as l^(-gamma), the bare propagator
  decays as l^(-beta) with beta ~ (1 - gamma)/2; beta above that gives an anti-persistent price, below it a persistent one
  (BKP p. 9). EBK: for large-tick stocks a "permanent and non-fluctuating" impact per event fits (abstract), the realized
  gap when a market order moves the price "is in fact larger than the unconditional average" (p. 14), and for small ticks
  the gap fluctuates with the flow.
- **Condition.** Equity event data (LSE, Paris, NASDAQ), many thousands of events.
- **Bearing on the account.** For Kraken's thin coins the tick is coarse relative to the spread, which is EBK's large-tick
  case. Two things follow. Sign memory means a bid placed against recent selling fills sooner and with more adverse
  move. And the markout of a fill should scale with the gap behind the touch, which R514's decision-time book has. Both
  are conditions on R513's maker route, which R545/R546 are re-measuring on executions.
- **Tests.** T6 (flow-sign conditioning), T7 (tick-regime split). Both wait on R545.

### 2.8 Pedersen (2015), *Efficiently Inefficient*, Introduction

- **Mechanism.** "the expected return may not be very attractive even if the price deviates significantly from its
  efficient level" (p. 5), because tomorrow's price can be further away and liquidity costs are large. The profit of
  liquidity providers is set so that after costs more entry is not worth it (pp. 4-5).
- **Bearing on the account.** This is the argument behind `open_questions.md` D1 (does the top-20 gap predict the book's
  next return), which already has a low prior. Nothing new.
- **Test.** None (duplicate of D1, D2).

### 2.9 Lo (2005), Adaptive Markets Hypothesis, JIC 7(2)

- **Mechanism.** "arbitrage opportunities do exist from time to time" (p. 34); strategies "may decline for a time and
  then return to profitability" (p. 35); a rolling 5-year first-order autocorrelation of the S&P index moves in cycles
  (Figure 2, p. 35). Profit opportunities fall as competitors enter.
- **Bearing on the account.** Supports the lab's treatment of A1 as a decaying level (cycle 8, about -30% a year) and
  gives no new falsifiable claim beyond rolling efficiency gauges (T8 covers the cheap one).

### 2.10 Ilmanen et al. (2021), JOIM 19(4)

- **Result.** "little evidence that arbitrage activity has altered factor premia" in the post-publication period, some
  evidence of overfitting in the original sample, and timing "relatively modest predictability that likely fails to
  overcome implementation costs" (pp. 15-16, abstract and introduction).
- **Bearing on the account.** The same message as R541's s measurement. Valuation-spread timing is their best timing
  signal, which is open question D1/D2 for the carry book. Sections 2-5 (the actual tests) were not read.
- **Test.** None.

### 2.11 Jaimungal et al. (2013) slides and Lehalle (2014) decks

- **Jaimungal.** Glosten-Milgrom: with probability alpha of an informed trader, "spread = alpha * (V_high - V_low)"
  (slide 44). Fill probability of a resting order is exp(-kappa * delta) (slide 63). Order imbalance rho = V_bid/(V_bid +
  V_ask); in the slide's MSFT sample of 1,152 orders, rho > 0.75 was followed by 84% buys (slide 23).
- **Lehalle.** Decay of impact after a metaorder to two thirds of temporary impact is a fair-pricing condition (slide 43 of
  the 2/3 deck). The slides add no equation not already in the lab's micro notes.
- **Bearing on the account.** The Glosten-Milgrom spread is the cleanest statement of why a weekend stock-perp book is
  wide: alpha is the chance that the next trader knows the Monday gap. It predicts the weekend spread scales with the
  historical Monday gap, not with daily volatility. Recorded weekend books exist only since 2026-11-11 (4 weekends), too
  few to test; I do not rank it.

## 3. What I computed myself (descriptive, seen data, nothing registered)

### 3a. R462 events: sign split, sigma-normalisation, size (`experiments/xyzwknd_v1/results/events.csv`)

g = price + funding before costs, bp per market-weekend, all events (theta 0, matching the 928 / 447 counts and the +30.8
mean in FINDINGS). Weekend-clustered standard errors (my computation, no small-cluster correction).

| Split | Sample A (18 weekends) | Sample B (6 weekends) | Pooled (24) |
|---|---|---|---|
| W > 0 (fade is short) | +48.0, se 14.9, n 613 | -20.9, se 32.1, n 309 | +24.9, se 16.5, n 922 |
| W < 0 (fade is long) | -2.7, se 18.3, n 315 | +100.7, se 59.6, n 138 | +28.8, se 30.7, n 453 |
| Short minus long | +50.7, t 1.67 | -121.6, t -1.48 | -3.9, t -0.09 |

- **The sign asymmetry flips between A and B.** Gromb-Vayanos eq. 13 and Hong-Lim-Stein would both predict a bigger fade
  on W > 0 (A agrees); B reverses it. Pooled, there is none.
- **Sigma-normalising does not help** (A and B pooled, coins with at least 8 events). Using each coin's full-sample sd of W (look-ahead, which favours the idea), the top
  quartile of |W|/sd earns +50.7 (t 2.99); the top quartile of raw |W| earns +68.9 (t 3.33).
  Spearman with g: 0.19 for the normalised signal, 0.21 for raw |W|.
- **Size points the wrong way for diffusion** (A and B pooled, all events). The 12 large names R462 lists earn +13.8 (se 7.7, n 287); the rest +29.5
  (se 13.0, n 1088). Hong-Lim-Stein would put more reversal in the high-coverage names.
- **Reading.** Do not register a sigma-normalised or coverage-split weekend lane. The sign question is left to the
  forward lanes (T4): R530 averages a long side and a short side (`experiments/xyzbal_fwd/PREREG.md:95`), and R463's tickets carry the side.

### 3b. R488 weekly file: does capital follow funding? (`experiments/usdeflow_v1/results/weekly.csv`, 147 weeks)

- Spearman of USDe supply growth in week t with funding in week t-1: BTC 0.44, ETH 0.51; with the mean funding of weeks
  t-4..t-1: 0.39 and 0.46. R488's own post hoc already shows 0.47-0.61 with funding in week t, and funding's lag-1
  autocorrelation is about 0.7, so this cannot separate "capital chases yield" from a persistent level. p-values ignore
  autocorrelation and are overstated.
- In the weeks of the largest outflows (w <= -10%, n = 5; w <= -5%, n = 14), funding was already low (BTC 1.1e-5 and 0.9e-5
  per hour against 1.5e-5 unconditional) and did not rise the next week.
- **Reading.** Supports the first stage of Shleifer-Vishny's mechanism (capital moves with past yield). It does not show
  the second stage. USDe hedges one venue's spot-perp basis, not the Kraken/Hyperliquid design gap, so I do not propose a
  new lane.

### 3c. Simulation of stale-close correlation (my code, scratch only)

- **Bernoulli non-trading, LM88 §5 model, true correlation 1:** all-days correlation equals p (p = 0.95, 0.9, 0.8, 0.7
  gave 0.949, 0.901, 0.801, 0.699); keeping only trading days gives sqrt(p) (0.974, 0.949, 0.895, 0.836).
- **Intraday staleness, true correlation 1,** thin leg's daily close taken an exponentially distributed number of hours
  before the twin's: mean 1 h gives 0.960, 2 h 0.919, 4 h 0.834, 6 h 0.759.
- **Where it applies (read in code, not run).**
  - Under the frozen v1 engine a venue is fresh only if "the bar ending at that instant traded"
    (`lab/xfund.py:12`), so a close is at most one bar stale. For hourly bars my table gives 0.96 at 1 h: no real problem.
  - Under `lab/xfund_v2.py` (R525 and later, which is the engine behind the +21.96%/yr A1 figure), a venue is fresh when
    any traded bar ended in the day (`lab/xfund_v2.py:7-8, 33-34`), while the guard is still v1's `pair_corr` on
    last-trade closes (`lab/xfund.py:110-117`, `corr_min=0.9` at line 139). A coin whose last trade was at 03:00 is then
    fresh with a close 21 h stale.
  - I did not run the guard on data. I do not know the thin coins' real staleness, nor which engine each forward lane
    (R509, R510, R523, R527) uses. `corr_min` is a constructor argument, so the ablation needs no engine change.

## 4. Duplicate check

| Idea from the reading | Where the lab already has it | Verdict |
|---|---|---|
| Rank-weighted slots (AMP eq. 1) | R281 / M266: tilts by spread width and persistence, NULL at 30 trials | duplicate |
| Momentum, reversal, lead-lag (AMP, LM90) | M034, M117, M142 (R219), M146, R222, R282, M017, M181 | duplicate; cost-killed at taker cost |
| Valuation-spread timing (Ilmanen et al.) | D1, D2 in `open_questions.md` | duplicate |
| Capital flow into arbitrage (SV) | R488 NULL (USDe), R412/R413 | duplicate; first stage added in 3b |
| Maker fills, queue, markout (Albers, Harris, LM-Zhang) | R498, R513, R514, R543-R546, MK1-MK3 | duplicate except T2, T6, T7 below |
| Weekend thresholds, rel version | R462 diagnostics, R463, R530 | duplicate; sign split not reported anywhere (`cells.csv` groups are all, etf, rel, single) |
| Stops after adverse moves | R526 (hourly stop worsens drawdown, "contested") | partly; T5 conditions on shock size, R526 does not |
| Identity guard variation | none: 0.9 / 30 d / 20 obs in carry5, xfund_eea, xfund_fwd, xfund5_fwd, xfund_bfx, xfund_kd, carry_v2_audit and more | **not run** |
| Hedge-on-fill pair cost, Kraken + HL | R498 (Gate + Binance only); R514 PREREG:54 says HL legs not measured | **not run** |
| Variance ratio of pair P&L | only a feature in M314, and the lag-1 autocorrelations in `gap_breadth_ext_v1/FINDINGS.md:28` (-0.31 to -0.64) | **not run** as VR(q) |

## 5. Ranked tests (up to 8). P = assumed chance the test meets its pass condition; cost in my hours

None of these needs real money. All are measurement or held-data lanes and would need their own PREREG, trial count and
registry row. Values are on the stake, assumed, to rank only: 1 point of net level on EUR 2k is EUR 20 a year, on EUR 10k
EUR 100.

| Rank | Id | Test | Source | P | Cost | Kill criterion |
|---|---|---|---|---|---|---|
| 1 | T1 | Re-run the A1 book (Kraken + Hyperliquid, v2 engine as in R525, 2x cost) with the identity guard on synchronous mark closes instead of last-trade closes, and across thresholds 0.80, 0.85, 0.90, 0.95. One primary cell: mark guard at 0.90 vs the last-trade guard at 0.90. Also report each rejected pair-day's staleness (hours since the thin leg's last trade). | LM88 §5; GV eqs. 7, 11 | 0.25 | 6 h, held data | Primary paired daily net gain below +1.0%/yr or NW t below 1.64; or under 10% of the baseline's rejected pair-days become accepted; or worst day at 2x below -2%, or any added pair exits through BLOWOUT |
| 2 | T2 | Hedge-on-fill pair cost of a resting Kraken thin leg with the Hyperliquid hedge taken 5 s after the fill. Record HL book at decision and at fill; price the pair, not the leg. Forward, 30 days, H = 1 h like R514. | Harris pp. 41-43, 20; R498 | 0.45 | 8 h recorder plus 30 days | Mean pair saving below +2 bp, or below 50% of R514's single-leg saving, or mean HL hedge move against the fill above 2 bp |
| 3 | T3 | Weight A1 slots by 1 / residual sd, with residual sd = sqrt((1 - rho^2) * sigma^2) of the two legs over the guard's 30-day window, against equal slots, same engine, paired days. | SV p. 50; GV eq. 7 | 0.20 | 3 h, held data | Sharpe gain below +0.15 at 2x, or paired-difference NW t below 1.64, or max drawdown worse by more than 0.5 point |
| 4 | T4 | Pre-write one directional prediction for R530 and R463 before their journals are read: net of the short side (W > 0) minus net of the long side (W < 0) is at least +20 bp at 15 forward weekends. No new data. | GV eq. 13; B-T §5.2 | 0.15 (A +50.7, B -121.6, pooled -3.9) | 1 h, then wait for about 15 weekends | Difference below +10 bp, or one-sided weekend-cluster sign-flip p above 0.10 |
| 5 | T5 | After a pair-day with price-spread P&L below -3 sd of its trailing 60 days, regress the cumulative price-spread P&L of days +1..+5 on the shock, separately for the "agree"-filtered book and the unfiltered one (P12 and P4). SV and GV predict continuation. | SV Prop. 4; GV §3.4 | 0.20 | 3 h, held data | The shock coefficient shows reversion or zero (95% interval above 0) in both books: the no-stop rule stands. If continuation holds, the number sets a loss cap, not a new strategy |
| 6 | T6 | Skip a resting Kraken order when the trailing 5-minute signed trade volume opposes it; compare net saving per order including unfilled fallbacks, against the unconditional rule, on R545's execution rows. | Lillo-Farmer, BKP, EBK; Harris p. 23 | 0.25 | 6 h, after R545 reads | Net saving gain below +1 bp per order, or NW t below 2 over 60+ days, or fill rate down more than 5 points. Moot if R545 returns ARTIFACT |
| 7 | T7 | Split R513/R545's saving by tick-to-half-spread terciles (large-tick coins vs small-tick) from Kraken's instrument tick sizes, and by the gap behind the touch from R514's book. | EBK pp. 13-15 | 0.30 | 3 h, after R545; `rows.parquet` is not in this checkout | Terciles differ by under 2 bp, or NW t below 2: the tick regime is irrelevant to the route |
| 8 | T8 | Lo-MacKinlay VR(q) with robust z* for q = 5, 10, 20, 40 days on A1's daily net (P12 and each pair) at 1x, to size the multi-week variance in `stake_kelly.py` from data instead of square-root scaling. | LM88 eqs. 11-13 | VR below 1 at 20 d: 0.80; changes the stake: 0.10 | 2 h, held data | The 20-day VR confidence interval includes 1, or the implied stake change is under 5% of the stake: sqrt-time scaling stays |

**Why this order.** T1 and T3 act on E and run on held data, so they cost hours. T1 has a mechanism, a simulation that
shows the guard threshold is inside the range where staleness alone flips it, and no prior ablation anywhere in the lab.
T2 is the only item that removes an unmeasured assumption from the stake pair itself, but it needs a month, so it ranks
under the two held-data tests. T4 is nearly free but its evidence is split. T5 is the J input and R526 argues against it.
T6 and T7 depend on R545. T8 has the highest chance of a clean result and the lowest decision value, since the venue
failure term binds first (`reading_chain_20261203.md` §8).

**Considered, not ranked.**
- Crypto value + momentum 50/50 with a funding-liquidity state (AMP): prior about 0.08. About 5 years of monthly data, so a
  Sharpe 0.5 combination gives t about 1.1; the test cannot decide. The momentum half is already NULL at cost.
- Sigma-normalised weekend signal and coverage-split weekend fade (GV, B-T): checked in 3a, not supported.
- Glosten-Milgrom weekend spread against the Monday gap (Jaimungal slide 44): 4 weekends of books, too few.
- Valuation-spread timing, rank-weighted slots, USDe flow: duplicates (section 4).

## 6. Not read, not verified, not run

- **Not read:** all chapters of the books listed as inaccessible; Harris 2015 chs. 4, 6, 7; AMP tables and Internet Appendix;
  GV §3.6-4; Ilmanen et al. §2-5; Barberis-Thaler outside §2 and §5.1-5.2; EBK §2-4, 7; Lillo-Farmer after the introduction;
  Jaimungal slides on optimal liquidation; Lehalle deck 1/3 beyond titles; Lo-MacKinlay 1990 nonsynchronous trading
  (image-only); Wiley's AFML bonus PDF.
- **Not verified:** the Shleifer-Vishny quotes against an open version (see section 1). Lo-MacKinlay eq. 33's printed
  form is garbled in the extract; (1 - p)^j is my re-derivation, and I confirmed the sqrt(p) and p results by simulation
  only. Garbled equations in the LM88 and LM90 extracts were read from the surrounding text, not from page images.
- **Not run:** `python -m lab integrity`, the test suite, any lab script, any market download. The three computations in
  section 3 used only committed result files and a toy simulation. The lab's `data/` tree holds only `oracle_echo` and
  `rth_night` in this checkout, so T1-T3, T5, T8 were not dry-run.
- **Statistical caveats on section 3.** Seen data; post hoc; weekend-cluster errors without a small-cluster fix; 6 clusters
  in sample B; the coin sd used a full sample.
