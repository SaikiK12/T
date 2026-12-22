# Scout: convex and positive-skew candidates (2026-12-22)

Scope: predictable big moves (size, timing, path) where the instrument to own them is cheap. Excluded as already
held by others: time-series momentum (R800), event-day straddles and weekday volatility on Deribit (Kiro, R751).

## 0. How far I could read (say this first)

- **Read in full text, from the PDF text (extracted locally with pdftotext):** Lucca and Moench (2015, NY Fed SR 512 text,
  `papers/zs9nqc.txt`); Lou, Polk and Skouras (2019, JFE published PDF, `papers/6mvf1v.txt`); Avellaneda and Zhang
  (LETF path-dependence, `papers/b089ub.txt`); Fed FEDS 2013-54 on VVIX (`papers/7ywzjj.txt`).
  Paths are under /tmp/claude-0/s/502728273239/scratchpad/room/.
- **Abstract or search snippet only (NOT read):** Kelly and Jiang (2014, RFS); Bollerslev and Todorov (2011, JF);
  Corradi, Distaso and Fernandes (2020, JASA); Goyal and Saretto (2009, JFE); Cheng and Madhavan (2009, JOIM);
  Moreira and Muir (2017, JF; NBER returned 403); the token-unlock claims (industry sources only).
- **Blocked by the proxy:** nber.org paper pages (403 on w22208, w19375 PDFs), lse.ac.uk HTML, sciencedirect (403),
  frbny.org (DNS refused), jstor (page error). I did not route around the refusals.
- **Found by search and wrong for the purpose:** Mitchell, Pulvino and Stafford (2002, JF) is on equity carve-out
  mispricing, not convertible arbitrage, so no convertible-arbitrage candidate survives this scout.
- **Lab overlap checked only by seen_rounds hit lists:** `tail`, `skew`, `jump` and `momentum` hit pages such as
  `docs/reviews/room_20261125b/options_archive.md`, `docs/archive/reflection_20261126_tail.md` and
  `docs/archive/literature_edges_verified_20261207.md`. I did NOT open them, so each overlap claim below is marked
  "to check". GEX is covered by `docs/methods/gex.md` (rung table; GX6 and R528 NULL); OT1 and O2, O7d, RANGE1 and
  CONVEX1 are in `docs/reviews/open_questions.md` (lines 48, 64, 83-89). `docs/reviews/twenty strategies` does not exist.
- The CONVEX1 row of open_questions (TS momentum on 23 non-crypto series, 2013-2026) is already the lab's standing
  positive-skew candidate. Not repeated here.

## 1. Candidates (ordered by the ranking in section 3)

### C1. Low-VVIX timing for owning tail hedges (SPX puts, VIX calls)
- **Market:** US index options (SPX, VIX). **Instrument:** long 1-3 month 10-25% OTM SPX puts, or VIX calls.
- **Rule (formula):** Let V_t = VVIX_t (vol-of-vol index, units: vol points). Standardise z_t = (V_t − mean_252) / sd_252.
  Buy the hedge when z_t ≤ −1 (cheap convexity); flat otherwise. Hold to expiry or to a profit target.
- **Paper:** Federal Reserve FEDS 2013-54, "VVIX-based tail risk" (Introduction and Section 2; authors not captured in
  the text I extracted; I read the body text myself, `papers/7ywzjj.txt`).
  Quote (under 25 words): "a higher level of the VVIX index predicts lower tail risk hedge returns three to four weeks
  into the future". Figures: a 1 SD rise in VVIX is associated with a 1.32% to 2.19% fall in next-day SPX put returns
  and a 0.68% to 1.01% fall in next-day VIX call returns. I did not locate the table number in the extracted text
  (to check). Sample: the VIX-option sample starts 2006-05-01 (`papers/7ywzjj.txt:346`) and runs to about 2012-2013.
- **Mechanism:** tail-hedge buyers (pensions, funds with crash mandates) buy puts when vol-of-vol is high; that demand
  raises the hedge price now and lowers its later return. Owning hedges when VVIX is low buys them from those who
  are forced to pay up later.
- **Break-even:** a long put that costs premium P, loses P on expiry, and wins K-fold on a crash: hit rate needed
  for zero net is p* = (s + c)/(s + T) with s = premium at risk (the stop, ~the whole premium), T = the target
  payoff, c = round-trip cost. For a 10% OTM 2-month put bought at a 20-30% implied: c ≈ 4-8% of premium (assumed,
  bid-ask on SPX). Break-even hit rate with T = 3 premiums: about 25-30%. (assumed numbers; to check on quotes.)
- **Events per year:** about 3-6 low-VVIX entry windows a year (assumed; to check on VVIX history).
- **Data:** VVIX and VIX daily (CBOE, free); SPX option quotes (paid; OptionMetrics or Databento). Free proxy: VIX
  history only, which does not show the put's cost.
- **Skew of payoff:** positive by design (small premium loss, large crash payoff). Good fit to rule 17.
- **Post-publication:** not checked.
- **Cheapest decisive test:** on VVIX history, the forward 20-day return of a 1-month 10% OTM put proxy against the
  z ≤ −1 subset, against all days. Power: if the published effect is halved (SPX put about +0.7 to 1.1% per 1 SD),
  with about 40 independent windows the expected t is about 1.0 (assumed SD of the put return, large). Needs a
  longer sample before the test can be decisive. **Overlap:** OT1 (0DTE daily puts) is a different horizon; to check.

### C2. Pre-FOMC announcement drift (S&P 500 futures, 2pm to 2pm)
- **Market:** US index futures (ES, MES, MNQ as proxy). **Instrument:** long the index from 2pm ET on the day before a
  scheduled FOMC to 2pm ET on the FOMC day, flat otherwise.
- **Rule:** r_pre = ln(P_{t,14:00}) − ln(P_{t−1,14:00}), taken only on FOMC days (scheduled meetings). Position = long if
  the meeting is scheduled, flat otherwise.
- **Paper:** Lucca, D.O. and Moench, E. (2015), "The Pre-FOMC Announcement Drift", Journal of Finance 70(1), 329-371;
  NY Fed Staff Report 512 (revised Aug 2013). **Read in full text** (`papers/zs9nqc.txt`). Figures: the 24-hour
  pre-meeting return averages 49 basis points, t above 4.5 with Huber-White errors, for 131 FOMC observations
  (Sept 1994 to March 2011; Table 2, text around line 416). Other 2pm-to-2pm windows average under 0.5 bp. About 80% of
  annual excess stock return since 1994 falls in these windows (line 86). Quote: "has on average increased 49 basis
  points in" (line 83, the text's own wording).
- **Mechanism:** the paper's own list does not settle it. Candidates the authors discuss are uncertainty resolution and
  dealers' inventory; the paper says none fits all the evidence (line 75-ish, to check). Not a forced flow in the
  narrow sense.
- **Break-even:** no stop-target structure; it is a timed hold of about 24 hours. Net per event = 49 bp − c. With c
  about 1 bp round trip on ES, net ≈ 48 bp per event, roughly 8 events a year: about 3.9% a year gross, about 1.5 bp per
  trading day when in the market, about 0.15 bp per calendar day on capital (my arithmetic; in-sample).
- **Skew:** roughly symmetric over one day. It is NOT positive-skew by construction. Listed because the effect is
  the best-measured in this scout; the rule-17 question is whether its tails are fat.
- **Events:** 8 scheduled FOMC meetings a year (the paper: line 419).
- **Data:** FOMC calendar (free, Fed site); ES or MES 2pm prices (paid tick, or 1-minute bars from a free feed).
- **Post-publication:** not checked here. The paper's sample ends March 2011, so 2011-2026 is out of sample (in the
  paper's own terms). The lab must check its own FOMC windows before I write a figure for 2015-2026.
- **Cheapest decisive test:** the 24-hour ES return on scheduled FOMC days since 2015 against the same window on
  non-FOMC days. Power at half the published effect (24.5 bp): with about 90 post-2015 meetings and per-day SD of
  about 1.0% (assumed; VIX-dependent), t ≈ (0.245/1.0)·√90 ≈ 2.3. A 2-sided test at 5% has power about 0.6 (assumed).
- **Lab overlap:** seen_rounds hits were not checked. A check is needed before this goes to the register (to check).
  Not an event-day straddle, so it is not Kiro's R751 territory.

### C3. Overnight versus intraday clienteles (single-stock short-term reversal, US)
- **Market:** US single stocks (cash equities). **Instrument:** decile long-short on lagged one-month overnight or
  intraday return.
- **Rule:** at each month-end, rank stocks by lagged 1-month overnight return O_i = ln(Open_{t}/Close_{t−1});
  long the lowest decile, short the highest (Panel A), and the same on intraday I_i = ln(Close_t/Open_t).
- **Paper:** Lou, D., Polk, C. and Skouras, S. (2019), "A Tug of War: Overnight Versus Intraday Expected Returns",
  Journal of Financial Economics 134, 192-213. **Read in full text** (`papers/6mvf1v.txt`). Table 1, Panel A
  (sample 1993-2013, excess and CAPM and 3-factor): decile 1 by lagged overnight return earns −1.51% per month
  excess overnight and +1.62% intraday, the mirror image. Sample 1993-2013 (Table 1 note).
- **Mechanism:** clienteles: institutions trade intraday; retail and some funds trade at the open. The persistence of
  the overnight component and the reversal of the intraday component are the two sides of one tug of war.
- **Break-even:** monthly long-short spread about 3% gross, large cost on the short leg for small caps (the paper
  excludes prices below $5 and the bottom NYSE size quintile). For a French retail account without a short book,
  the long leg only: not tradable as written. Use the ETF on the decile, or the signal's sign on one ETF (assumed).
- **Skew:** approximately symmetric monthly; not positive-skew.
- **Events:** monthly rebalance, 12 a year.
- **Data:** CRSP daily (paid) or a free approximation (Yahoo, adjusted, with a survivorship warning).
- **Post-publication:** not checked.
- **Cheapest decisive test:** the monthly overnight-reversal spread on S&P 500 names from free daily data, 2013-2026,
  reported with its best year's share.
- **Power:** halved effect ≈ 0.75% per month; with about 150 monthly observations and cross-sectional SD about 6%
  (assumed), t ≈ 0.75/6 × √150 ≈ 1.5. Too weak to be decisive in one run. Not a priority.
- **Rank:** low. Included as a clean, read-in-full source on intraday versus overnight flow.

### C4. Leveraged-ETF end-of-day rebalancing on large days (US equity index)
- **Market:** US leveraged ETFs (2x and 3x on S&P 500 or sector indices, as a source of the flow; the trade is in the
  index future or the ETF).
- **Rule (formula):** LETF daily return R_L,i = β·R_S,i − ((β−1)r + f)·Δt (Avellaneda and Zhang, eq. 1,
  `papers/b089ub.txt`, Section 2.1), with β the leverage, r the reference rate, f the expense ratio, Δt = 1/252.
  Compounded over t: L_t ≈ L_0 · exp((β − β²)/2 · V_t) · S_t^β · (…) (eq. 4), V_t the realised variance of the
  underlying. The end-of-day rebalance forces the fund to buy (sell) the index in proportion to β(β−1)·R_S on the
  closing auction after a large move (my reading of eq. 4's exponent; to check against Cheng and Madhavan).
- **Papers:** Avellaneda, M. and Zhang, S. (2010), "Path-dependence of Leveraged ETF returns", SIAM J. Financial
  Math. **Read in full text** on the path formula (`papers/b089ub.txt`). Cheng, M. and Madhavan, A. (2009), JOIM 7(4):
  **abstract and snippet only** (its PDF is watermarked "Not for Distribution"; NOT read). The claim that aggregate
  rebalancing demand moves the closing S&P 500 return is from another paper's summary, not from Cheng and Madhavan
  (to check).
- **Mechanism:** the forced close-auction trade is the flow. Its sign on large days is the test.
- **Skew (of a long-the-flow trade):** unknown until tested. A "buy the close after a large up-move" trade could be
  short-convex. The decay term (eq. 4) is NEGATIVE for a holder: LETF holders lose to variance, so they are the
  short-convexity side. So the flow is the mirror of the trade you want unless the sign is reversed on days of large
  moves. Flag this as a risk, not as a finding.
- **Break-even:** the closing-auction impact on large days is not measured here. Not computed.
- **Events:** the top 1% of days by |R_S| (about 2-3 a year) and more in stress.
- **Data:** SPX close and LETF AUM and flow (free for the index; ETF flows paid).
- **Cheapest decisive test:** on the 20 largest |R_S| days a year, the S&P close-to-open-of-next-day return
  against the sign of β(β−1)R_S. Power: too few days; needs 10+ years of data.
- **Rank:** low-medium. Mechanism is real (the decay term is measured in eq. 4). The sign of the impact is not.

### C5. Cross-sectional tail-beta premium (single stocks, US)
- **Market:** US single stocks. **Instrument:** long stocks with low tail beta, short high (cash equities; a long-only
  test is the low-tail-beta leg).
- **Rule:** tail beta β_tail,i from the regression of daily returns on the market return on days in its extreme
  tail, with the monthly ranking used for the portfolio.
- **Paper:** Kelly, B. and Jiang, H. (2014), "Tail Risk and Asset Prices", Review of Financial Studies 27(10),
  2841-2871. NBER w19375 (August 2013). **Abstract and search snippet only.** The snippet reports: stocks with high
  loadings on past tail risk earn an annual three-factor alpha 5.4% higher than stocks with low loadings. I did not read
  Table numbers, the sample period or the t-statistic. These are to check.
- **Mechanism:** tail risk is priced as a premium; the high-tail-beta stocks are the ones institutions hedge with
  puts, so the premium is a compensation for the hedge cost. Short-leg-heavy: small cost of a short leg.
- **Skew:** a long-the-low-tail-beta book is roughly symmetric; the paper's claim is about the cross-section.
- **Post-publication:** not checked.
- **Rank:** medium on evidence; the cross-section needs a short-leg book that a French retail account cannot run
  cleanly (assumed). Not a positive-skew trade as stated.

### C6. Volatility-managed exposure (equity index, 1/variance scaling)
- **Market:** US equity index futures, scaled by realised variance.
- **Rule:** w_t = c / σ̂²_{t−1}, σ̂² realised variance over the prior month, c set to a constant risk target.
- **Paper:** Moreira, A. and Muir, T. (2017), "Volatility-Managed Portfolios", Journal of Finance 72(4), 1611-1644;
  NBER w22208. **Not read**: NBER returned 403. Counter-evidence: Cederburg, O'Doherty, Wang and Yan (2020, JFE)
  found the scaling does not hold out of sample; the lab's own file `docs/archive/literature_edges_verified_20261207.md`
  reports a live refutation on 8 alts (2025 window). I cite the lab's summary and did not verify it.
- **Skew:** the scaling cuts exposure before crashes, so it is positive-skew on paper. The out-of-sample result is the
  open question.
- **Rank:** low, because the source is the subject of an out-of-sample refutation and I could not read it. Not new.

### C7. Market-jump timing: most jumps occur overnight (US index)
- **Market:** US index futures (E-mini), overnight versus intraday.
- **Paper:** "Interpretable Systematic Risk around the Clock" (arXiv 2604.13458, 2026): claims most US market jumps occur
  overnight. **Snippet only.** Corradi, Distaso and Fernandes (2020, JASA, vol 115 issue 531, 1214-1226): integrated
  overnight E-mini jumps carry information on the SPDR and E-mini cross-excitation. **Snippet only.** Neither was read.
- **Rule (if it holds):** hold the index overnight in the window where jumps cluster, after a day with high realised
  jump intensity; its payoff is convex only if the jump is large.
- **Break-even:** cannot compute without the jump-count table. Not priced.
- **Rank:** medium-high idea, zero evidence I could check. The next step is to read Corradi et al. in full (JASA
  is paywalled; to check via the author's page, which the proxy may refuse).

### C8. Realised-minus-implied variance gap (single-stock options; buy when the implied is cheap)
- **Market:** US single-stock options. **Instrument:** long straddle (or delta-hedged option) on stocks where the
  realised-vs-implied gap is large and positive.
- **Paper:** Goyal, A. and Saretto, A. (2009), "Cross-section of option returns and volatility", JFE 94(2), 310-326.
  **Snippet only.** The snippet: a zero-cost strategy long the high realised-minus-implied gap and short the low gap
  earns straddle and delta-hedged returns.
- **Caveat:** the lab's own options family is 0 of 14 (`docs/reviews/open_questions.md`, OT1/O7d area; to check).
  This is the same family, so the test is not new unless it uses a different leg.
- **Skew:** long straddle = positive-skew at the trade level (small premium loss, large move win).
- **Rank:** low, because the lab has tested the family and the evidence is one snippet.

### C9. Token unlock events (crypto, altcoin perps)
- **Market:** crypto spot and perpetual futures. **Instrument:** short the token (perp) before a large unlock, or
  long the token's put-like hedge.
- **Rule:** short at T − k days before a scheduled unlock of size ≥ x% of float; cover at unlock day.
- **Source:** industry only. Keyrock (market maker) claims about 90% of more than 16,000 unlock events are followed by
  a price fall. A 2026 backtest (36-38 large events) concluded NO-GO after costs. Neither is a paper; neither was read.
  The claim is a vendor's, with the study unpublished.
- **Break-even:** short-side cost on alt perps is large (the lab's own measure: crypto perp cost about 10 bp round
  trip, per CONVEX1 row context). Not computable without the event table.
- **Events:** 20-60 large unlocks a year across major alts (assumed).
- **Skew:** a short is negative-skew (short squeezes). A long-put proxy is positive-skew but illiquid.
- **Rank:** low for evidence, but the most plumbing-driven idea here (forced token release). Test only with an
  on-chain unlock schedule.

### C10. Short-squeeze signal from days-to-cover (single stocks)
- **Market:** US single stocks. **Instrument:** long high-short-interest names on a squeeze trigger.
- **Status:** not researched in this scout. No paper pulled. Listed as an open candidate, with the recall constraint
  (borrow availability, the reason for the convexity) left unmeasured. Skipped in the ranking.

## 2. What is missing

- **Commodities, FX and rates:** no candidate survived. The brief asked for them. The margin-hike cascade idea (Brunnermeier
  and Pedersen 2009, RFS) could not be read: JSTOR returned a page error and no legal copy surfaced. Not claimed.
- **Full-text reading of the best three:** Kelly and Jiang, Bollerslev and Todorov, and Cheng and Madhavan are not
  read in full, and their figures above are snippet-level. They must be read before any PREREG.
- **Proxy refusals** (nber.org PDFs, lse.ac.uk, sciencedirect, frbny.org, jstor) limit this scout. I did not work around them.

## 3. Ranking (expected net bp per day of capital × P ÷ cost of the test; assumed numbers, labelled)

| Rank | Candidate | Net bp per day (assumed, in-market) | P (family base rate, assumed) | Test cost (h) | Note |
|---|---|---|---|---|---|
| 1 | C1 VVIX timing for tail hedges | ~1-3 bp/day if cheap-premium windows are held | 0.25 | ~6 h with VIX and VVIX history; options quotes needed | Positive skew by design; source read in full (FEDS 2013-54) |
| 2 | C2 Pre-FOMC drift | ~1.5 bp/day in market (0.15 calendar-day) | 0.4 | ~2 h on FOMC calendar and ES bars | Read in full; in-sample to 2011; test is cheap |
| 3 | C7 Overnight jump timing | not priced | 0.3 | ~8 h (paper access) | Zero evidence read; read Corradi et al. first |
| 4 | C4 LETF close-auction flow | not priced | 0.2 | ~10 h | Decay term read; sign of impact unknown |
| 5 | C3 Overnight versus intraday reversal | ~0.1 bp/day on the long leg | 0.2 | ~4 h | Read in full; short leg not tradable |
| 6 | C5 Tail-beta cross-section | ~0.5 bp/day (snippet 5.4%/yr, assumed) | 0.2 | ~5 h | Snippet only |
| 7 | C8 Realised-vs-implied gap | not priced | 0.1 | ~6 h | Family 0/14 in lab; snippet only |
| 8 | C6 Volatility-managed | not priced | 0.1 | ~2 h | Refuted out of sample per lab file |
| 9 | C9 Token unlocks | not priced | 0.15 | ~8 h (schedule data) | Vendor claim only |
| 10 | C10 Short squeeze | not priced | n/a | n/a | Not researched |

P values are my priors from the lab's family base rates in its open-questions rows (options 0/14; carry about 55%
pass), assumed; `scripts/base_rates.py` was not run. The ranking is a judgement, not a calculation: the bp/day
column is my arithmetic on published in-sample effects, not a measured net.

## 4. Assumptions and what could invalidate this

- The bp figures for C2 come from 1994-2011 in-sample; they may have decayed after publication. A post-2015 test is
  required before any money figure.
- C1's effect is from 2006-2013 VIX options; the sample is short and includes the 2008-09 crash, which may dominate.
- I did not verify any table number for C1 in the extracted text (the table is not located).
- Every "assumed" cost or SD in this file is a placeholder, not a measured quote.

## 5. Next steps for the lab (not executed here)

1. Read Kelly and Jiang (2014), Bollerslev and Todorov (2011) and Corradi, Distaso and Fernandes (2020) from a legal
   copy, with tables checked, before any of C5 or C7 enters the register.
2. Test C2 on ES 2pm windows 2015-2026 (cheapest decisive test, about 2 h).
3. Test C1 on VVIX history with a 1-month put proxy, then acquire SPX option quotes for the real cost.
4. Check the seen_rounds hit pages (`options_archive.md`, `reflection_20261126_tail.md`) before any of this enters the
   register, because those pages may already hold C1 or C2.
