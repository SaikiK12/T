# The chain: each next step tied to what it must read first (2026-12-03)

Owner, 2026-12-03: "Essaye de corréler tes suite et essaies avc des livres à lire." The next steps I listed this
morning were a menu: maker execution, HMRW's exact rule, re-selection, the interest-term fair value, netting and
sizing. A menu has no order and no reason to read anything first. This page ties them into one chain. Every step
answers one input of a single decision, and each has a source to read before its test is designed.

## 1. The decision they all serve
The stake on the carry books, decided the day the December reads land (`docs/reviews/december_decision_20261125.md`).
Thorp's growth rule needs four inputs, and today three of them are guesses:

| Input | What it is | Today | Where today's value comes from |
|---|---|---|---|
| E | net edge per book at the cost we will really pay | taker cost from book walks; maker measured on two venues only | `docs/reviews/recost_20261130.md`; `experiments/passive_kraken_v1/FINDINGS.md:26`; `experiments/gatefill_fwd/FINDINGS.md:18-19` |
| s | how much of the in-sample edge survives choosing the rule | fixed at one half, by Thorp's advice, not measured | `CLAUDE.md` (Thorp principle); `docs/SIZING_EVIDENCE.md:73-76` gives c* = t²/(t² + 1) but needs "the deflated, out-of-sample t", which the lab has never measured for the carry rule |
| J | the jump: a venue failing or one leg squeezed | venue-failure hazard in `scripts/stake_kelly.py`; squeeze not modelled | LUNA day −85.9% of one book without filters (`docs/strategies/STRATEGY_BOOK.md:92`) |
| ρ | how the books move together | −0.04 between two books' net funding (R508 and R519, 343 days); median 0.17 over the 12 pairs; about 0.35 in crash months | `docs/strategies/STRATEGY_BOOK.md:19-22` |

The December reads give E forward. Without s, J and ρ, the stake will still be a guess on the day they land.

## 2. The chain (each step, its source, what it changes)
| # | Step | Read first (legal copy) | Input it sets | Data | Depends on |
|---|---|---|---|---|---|
| 1 | **Re-select the rule out of sample** (carry rung i, `docs/methods/carry.md:116`): each year, pick among R275's books on past data only (240 of the 560: the MEXC sets no longer reproduce, see `experiments/carry_reselect_v1/PREREG.md`), hold the pick next year, and measure the decay from in-sample to out-of-sample | Hastie-Tibshirani-Friedman, *Elements of Statistical Learning*, ch. 7 (§7.10.2, "the wrong and right way"); Efron-Hastie, *Computer Age Statistical Inference*, ch. 6-7 (James-Stein, empirical Bayes); López de Prado, pitfalls 3-10 | s, and the out-of-sample t that `SIZING_EVIDENCE.md:75` needs | held: R275's frozen spec, replayed by `engine/` with daily rows kept | none |
| 2 | **A maker cost model for both legs**: fill probability, wait, adverse move and non-fill fallback, fitted on R513's rows | Albers-Cucuringu-Howison-Shestopaloff, "The Market Maker's Dilemma" (arXiv 2025); Guéant-Lehalle-Fernandez-Tapia, "Optimal portfolio liquidation with limit orders" (arXiv 1106.3279) | E at maker cost | held: `experiments/passive_kraken_v1/results/rows.parquet`; R498's FINDINGS only (its journal stays closed) | none |
| 3 | **The squeeze as a jump**: one leg's margin spikes while the other leg sits on another venue | Brunnermeier-Pedersen, "Market Liquidity and Funding Liquidity" (RFS 2009) and "Predatory Trading" (JF 2005); SST (BIS WP 1087, already read) | J, and a leverage cap per leg | held: R280, R478, daily highs and lows; Hyperliquid's public liquidations are not held | none |
| 4 | **Size the books together** | Thorp (2006), sections 1-6 and 8-10 (section 7 is read) | ρ in the stake, and the fraction per book | held: R525 daily pair series | 1, 2, 3 |
| 5 | **HMRW's exact rule on liquid coins** (carry rung g) | HMRW (read in full, `docs/methods/carry.md` §2) | a new E with capacity | held: `spot_1h`, `klines_1h`, `fundingRate`, `premiumIndexKlines_1h` | 2 (it is a maker trade in the paper) |
| 6 | **Predatory flows around public liquidations** (open question P1) | Brunnermeier-Pedersen 2005 (step 3's read) | a new payer, low prior | not held | 3 |
| 7 | **Signed option flow to volatility** (GEX rung h) | Alexander, Deng, Feng, Wan (arXiv 2109.02776), cited in `docs/methods/gex.md:35` | none of the four; a separate family | held (hourly IV per instrument) | none |

Steps 1-3 can run side by side. Step 4 consumes them, and the December reads supply forward E. Step 5 waits for step
2's cost model, since HMRW's trade is a maker trade. Step 6 shares step 3's reading. Step 7 is outside the chain: options
are 0 of 14 here, and its only claim on time is breadth.

## 3. Choice table (CLAUDE.md step 2)
P is the family's pass share from `scripts/base_rates.py` today (carry 16 of 29, 55%; flow 1 of 14, 7%; options 0 of
14), or assumed where marked. Value is what the step adds a year at stake 1 to the capacity of the books (assumed
ranges; card A1's capital at 20 slots is $40-100k, and 97% of its return comes from coins trading under $100k a day on Kraken, `docs/strategies/STRATEGY_BOOK.md`, card A1). Cost is my hours.

| Step | P | Value if true, €/yr (assumed) | Cost, h | P × mid value ÷ cost |
|---|---|---|---|---|
| 1 re-selection | 0.55 (carry); the PREREG's forecast lifts T1 to 0.60 with one named piece of evidence | 200-2,000: it sets s for every book, in both directions | 5 | 121 |
| 2 maker model | 0.55 (carry) | 100-500: A1 already clears its real cost; the gain is on the thin Gate and KuCoin legs | 3 | 55 |
| 3 squeeze jump | assumed 0.3 that it moves the leverage cap | 100-1,000: avoided loss | 4 | 41 |
| 5 HMRW exact | assumed 0.05-0.10 (`m047_discovery/README.md`) | 500-5,000: liquid capacity | 7 | 29 |
| 6 liquidation flows | 0.07 (flow) | 0-2,000 | 12 | 6 |
| 7 GEX volatility | about 0.03 (options 0 of 14) | 0-1,000 | 6 | 2.5 |

**Pick: step 1 first, with step 2 next.** Step 1 is the only one whose answer changes every book's stake. Its book
readings are what the owner asked for, and the lab has never run it. Among the carry tests, the one walk-forward
window is R506 on CME (`docs/reviews/room_20261202/audit_carry_tests.md:172`), and R531's purged walk-forward trained a
filter on top of a fixed rule (`audit_carry_tests.md:120`); no test chose the crypto rule itself from past data. **Binding constraint:** the stake has no measured s, so the
constraint is an idea and a method, not data; the data are held. **Lens not used last session:** "Change the scale",
from one book to the portfolio of 240 replications.

## 4. Reading status
The five sources of steps 1-4 are with the room today (`docs/reviews/room_20261203/`). Each report quotes its pages,
and `scripts/verify_citations.py --corpus` checks the quotes against the text of the PDFs. What I verified myself is
in section 5 below, filled after the reports.

## 5. What the readings changed
Quotes in the room's reports were checked with `scripts/verify_citations.py --corpus` against each PDF's text. The
few misses are titles or quotes broken across lines; I found each of those in the text myself. I read the
passages below on the page.

| Source | Quotes found / checked | The passage that matters (read by me) | What it changes |
|---|---|---|---|
| López de Prado (2018), pitfalls 3-10 (`reader_lopez_pitfalls.md`) | 75 / 75 | Pitfall 9: in a walk-forward "a single scenario is tested (the historical path), which can be easily overfit", and "the initial decisions are made on a smaller portion of the total sample"; the remedy is many train/test paths (CPCV) | **Step 1's design:** CSCV's probability of overfitting is reported beside the single walk-forward path, and the trial count goes in the registry. The lab's note that pitfalls 1-2 are on pp. 4-5 is off: pitfall 1's heading is on p. 3. |
| Thorp (2006), sections 1-6 and 8-10 (`reader_thorp_rest.md`) | 58 / 63; the 5 misses are a title and fragments | Eq. 8.2 (p. 418): F* = C⁻¹[M − R], one fraction per book from their covariance. Example 6.2 and Table 5 (pp. 404-405): the best fraction per bet rises as the correlation falls. P. 417: "We would expect returns in the future to regress towards the mean", so "“fractional Kelly” is prudent to the extent the results of the Kelly calculations reflect uncertainties." Section 4: one size's lead over a neighbour grows like √n, so a size can take years to prove | **Step 4:** `scripts/stake_kelly.py` sizes the forward pairs as one combined book (`BASES`, line 24). Thorp's joint rule gives each book its own fraction from the covariance, and the crash-month correlation (0.35) must be one of the cases. My inference: a size is better chosen by its drawdown odds, P(ever down to x) = x^(2m/s²) (p. 394, a Brownian approximation), than by waiting for it to prove itself. |
| Brunnermeier-Pedersen (2009, NBER w12939; 2005, JF) (`reader_bp_liquidity.md`) | 62 / 63; the miss is the report's page-format note | Netting needs one financier: "a large hedge fund finances its trades using several brokers" (p. 10), and under stress scenarios with perfect correlation "the portfolio margin constraint coincides with position-by-position margins". Prop. 2, when the financier is uninformed and a liquidity shock is rare: margins rise with volatility and illiquidity shocks (m = σ̄ + θ̄\|Δp\|). Predatory trading: "others also sell and subsequently buy back the asset"; the overshoot is smaller with more predators (Prop. 3) | **Step 3** (my inference from the paper's point that netting needs one financier): a two-venue carry pair gets no margin netting. A squeeze raises both legs' margins while the hedge offsets only the P&L, and the gain sits on the other venue. The jump J is a per-venue constraint on the gross margin, not on the net delta. **Step 6 (P1)** now has a signed prediction: a rebound after public liquidation clusters, larger when fewer accounts trade against them. The data are not held. |
| Albers et al. (arXiv 2502.18625); Guéant-Lehalle-Fernandez-Tapia (arXiv 1106.3279) (`reader_maker.md`) | 68 / 70; the 2 misses are a heading and a quote broken across lines, both found in the text | Albers, Binance BTC perp, touch orders only: the 5-second markout over all orders, filled or cancelled, is "approximately −0.8 bp, or −0.3 bp net of rebate" (p. 20); for filled orders at 1 second it runs from −0.06 to −1.16 bp by queue position (Table 1, p. 19), worse at the back of the queue. Fill probability falls as the queue ahead grows. Guéant: with a deadline T and a liquidation cost b at T, the quotes converge near T to a value set by b, and the paper warns against a limit-only model in practice | **Step 2:** R513's design (rest at the decision time, cross at H hours) is Guéant's deadline structure with b = the taker cost. Legging is already priced: R513 counts an unfilled leg's drift against the decision mid, which is the right measure for a pair whose other leg is entered at once (`experiments/passive_kraken_v1/FINDINGS.md:18`). Neither paper models two legs. What is missing is fill against distance and queue, and any measurement on Hyperliquid, Deribit or Bitfinex legs. **Q5** (`registry/refresh_queue.csv`) was parked for want of a liquid-venue maker measurement. On liquid BTC, a filled maker order saves the fee gap less about 1 bp of adverse move. At Binance's 5 bp taker and 2 bp maker (the lab's fee map, `research/intake/fee_map_20261116_venues.csv`, read from Binance's FAQ example, not its live table) that is about 2 bp a side, and less after non-fills. A cost-killed null whose gross misses its costs by more than about 2 bp a side cannot be rescued by maker orders on a liquid venue (my arithmetic, not the paper's). |
| ESL ch. 7 (§7.4-7.7, 7.10-7.12); CASI ch. 6-7 and §20.3 (`reader_selection.md`) | 137 / 140; the 3 misses are the report's own bracketed page notes | ESL §7.10.2: predictors chosen on all 50 samples, then cross-validated, gave "the average CV error rate was 3%" against a true 50%. Samples "must be “left out” before any selection or filtering steps are applied". CASI §20.3: the winner among 6,033 "has almost certainly been lucky… This is the essence of selection bias". Tweedie with a normal prior is "(almost) the James–Stein estimator". §7.4: "Shrinkage estimators work against cases that are genuinely outstanding" | **Step 1's design:** the rule is chosen inside each training window and the test year never sees the choice. A posterior of the James-Stein form (`lab.inference.eb_shrink`: normal prior, method-of-moments variance) is scored as a prediction of the pick's next-year net, beside "keep half" and "keep all". It is reported, not decided, because the 240 books are correlated and the pick may be an outstanding case. |

## 6. Step 1's result (R541) and what it changes
R541 ran once on 2026-12-03 from its frozen PREREG (`experiments/carry_reselect_v1/FINDINGS.md`). It is gate 0, on seen
data, and the menu of 240 books was chosen with hindsight.

| Number | Value | Source |
|---|---|---|
| Pick chosen on past NW t, held next year, 2x cost, 2023-2026 | +8.29%/yr, NW t 3.08 | `FINDINGS.md:46` |
| Same, 3x cost | +5.21%/yr, t 1.89 | `FINDINGS.md:46` |
| Equal weight of all books, 2x | +1.76%/yr, t 1.03 | `FINDINGS.md:48` |
| Realized shrink s (out of sample over in-sample), NW-t ranking / iid-t ranking, four decisions | 0.556 / 0.372 | `experiments/carry_reselect_v1/FINDINGS.md` |
| The card's fixed rule alone, same measure, three decisions (no selection in it) | 0.48 | same; the room's critic, rerun by me |
| Error of "keep half" / empirical Bayes / "keep all", annual points | 4.62 / 9.34 / 9.93 | `FINDINGS.md:61` |
| 2026's share of the pick's sum (nine months) | 43% | `FINDINGS.md:34` |
| Positive-part James-Stein factor c = 1 − 1/t² on the out-of-sample t (`docs/SIZING_EVIDENCE.md:76`) | 0.90 at 2x (t 3.08); 0.72 at 3x (t 1.89) | my arithmetic |

**What it changes, step by step (each a lead; the readings that set it in brackets):**
- **Step 4, s.** The rule-choice haircut is measured at 0.37-0.56 on this window, not assumed at 0.5 (Thorp p. 417;
  CASI §20.3). Times the James-Stein factor on the out-of-sample t, the edge to stake is about 0.50 of the in-sample
  level for the NW pick at 2x and about 0.35 for the iid pick (0.372 × 0.95). So `scripts/stake_kelly.py`'s edge row
  1.0 is no longer a case to read; rows 0.5 and 0.25 bracket it. The transfer from R275's Binance/Gate/Hyperliquid
  books to the forward design-gap pairs that `BASES` describes is assumed, not measured.
- **Step 4, ρ (my inference).** The shrink was a move in time shared by all books: the pick and the equal-weight book
  moved the same way from in-sample to the next year in 4 of 4 years, and empirical Bayes toward the mean book did not
  help (CASI §7.4: "Which others?"). A covariance of daily returns does not hold that. In the joint sizing, the edge's
  uncertainty should enter as one shared draw of the level per year, not as independent errors per book, so
  diversifying across books does not diversify the decay (Thorp eq. 8.2 assumes the means are known).
  **Corrected in section 7:** the next-year errors of the 240 books are mostly each book's own; the shared draw is not
  established.
- **Step 2, E.** Costs decide whether this is money: the pick's t falls from 3.08 at 2x to 1.89 at 3x, and the NW picks
  are the concentrated K = 3-5 books, which hold the thin coins where taker costs are highest (R498, 33 thin Gate
  contracts hedged on Binance at $5k: 141.8 bp a pair by taker, 34.9 bp by resting the Gate leg,
  `experiments/gatefill_fwd/FINDINGS.md:18-19`). R513's rows are Kraken orders; they set a maker model's form, not the
  Gate and Hyperliquid legs these picks use (Albers: fills and markouts depend on the queue; Guéant: the deadline
  cost b is the taker cost). Step 2 therefore fits R498's Gate summary beside R513's Kraken rows, and Hyperliquid's
  legs stay unmeasured.
- **Step 2, the scale (my arithmetic).** R498's pair is one crossing on each venue (`experiments/gatefill_fwd/FINDINGS.md:27-28`),
  so 141.8 bp a pair is about 71 bp a leg-side by taker and 34.9 about 17 by the maker route. R541's 2x and 3x are
  14 and 21 bp a leg-side. If the picks trade contracts as thin as R390's Gate legs, taking costs over three times
  the 3x case, and only resting the Gate leg brings the cost near it. Which coins the K = 3-5 picks hold, and their
  measured book walks at the stake's size, is the cheapest decisive observation for this result.
- **Step 1's own next rung.** López de Prado's pitfall 9 holds: one walk-forward path, and the verdict flips with the
  ranking statistic (NW: ADDS; iid: NEUTRAL). CPCV over the selection itself (many train/test paths, with the
  choice made inside each) is the higher rung. The CSCV PBO reported (0.009) ranks by in-sample Sharpe and says the
  ranking is stable, not the level.

## 7. Second round of readings (2026-12-03 afternoon) and what I checked myself
Owner, 12:07 UTC: "Continue tes lecture ou autre et fait tes suite si nécessaire tes obliger de taffer en parallèle et
de faire ça bien". Four readers (steps 2-4) and four scouts (the daily breadth sweep) ran in parallel while I measured
R541's picks. Reports are in `docs/reviews/room_20261203/`. Two room agents called a tool their rules forbid (a session
archive call, refused; a documentation index read); neither changed anything.

| Source (report) | What I checked myself | The passage that matters | What it changes |
|---|---|---|---|
| Kan-Zhou, JFQA 2007, Zhou's own copy (`reader_kan_zhou.md`) | Eq. 42 on the page image of p. 635 | c* = [(T−N−1)(T−N−4)/(T(T−2))] · [θ²/(θ² + N/T)]; "If Σ is known, then c* will consist only of the second term, which thus accounts for the estimation error in μ̂" | For one book the second term is t²/(t² + 1), the lab's formula (`docs/SIZING_EVIDENCE.md:73`). For K books sized together the penalty is K/T against the combined Sharpe. Their μ̂ ~ N(μ, Σ/T) is sampling error around a fixed mean; the decline R541 measured is the mean moving in time. **Step 4:** the edge to stake is s (time) × c (sampling), two factors, not one |
| My measurement on R541's 240 books, 2024-01..2026-09 at 2x (seen data, descriptive; scratch `picks/common.py`, `picks/omega.py`) | — | Deviations of each book from its own mean: mean pairwise correlation across books 0.19 by year (3 periods), 0.51 by quarter (12), 0.32 by month (34). But the errors that matter for sizing, a book's next-year net minus s × its past net, are mostly the book's own: the part shared by all books in a year is 0-29% of their variance (0.00 for K = 10-20, 0.29 for K = 3), and for the K = 20 books the year × venue-set cells explain 12%. In 2025 the venue sets moved apart: binance+gate K = 20 books went from −1.05% in sample to +8.83% out of sample while gate+hyperliquid went from +8.52% to −4.37% | **Step 4, not what I first wrote.** I first read R541 as a level error shared by all books. The next-year errors say otherwise: they are large (SD about 11-17 points a year on a 2x net of about 5%) and mostly specific to each book's parameters and venue set. Three years cannot fix the shared part. The joint sizing should carry the measured error covariance (a venue-set block, not one common draw), and K_eff stays an open question (KE1) |
| MacLean-Thorp-Ziemba 2010 (Berkeley draft); Chopra-Ziemba 1993 through MTZ's Table 1 (`reader_kelly_errors.md`) | Table 1's rows in the draft's text | Errors in means cost 5.4, 22.5 and 56.8 times errors in covariances at risk tolerance 25, 50 and 75 ("about 20:2:1"); fractional Kelly α = 1/(1 − δ) holds for lognormal assets only | The reader's arithmetic, which I checked: if the true mean is s × the in-sample mean, half Kelly on the in-sample mean is 0.5/s = 0.89-1.35 times true Kelly at s 0.37-0.56. **Half Kelly alone is no margin.** The lab's rule (halve the edge, then half Kelly) is 0.25/s = 0.45-0.68 of true Kelly, which is where the margin is. Chopra-Ziemba itself has no legal copy found |
| Lo-MacKinlay-Zhang, NBER w6257 (`reader_limit_fills.md`) | R513's rows (`experiments/passive_kraken_v1/results/rows.parquet`), thin coins at H = 6 h, 12,376 orders | Touch-based fills "vastly underestimate" execution times; filled orders cost −9.29 bp, unfilled +155.44, taker 20.01, fill rate 0.852 | **Step 2:** the maker saving breaks even at a fill rate of 0.822. A shortfall of 3 points (queue, latency, cancels) erases it, and each point costs at most 1.65 bp (the marginal misses are milder than the average miss). The decisive observation is real fills (open question N2, the owner's act); the desk analogue is a fill-by-distance ladder on R513's candles. **Corrected the same day (L086):** the queue is not a risk for R513's decided rule. A print strictly through the limit fills every order at it, which the reader's own section B2 says; I had read only its number. What remains is latency and the decision price, tested by R543 (`experiments/maker_latency_v1/`): **FRAGILE**. Without the first five-minute candle the saving falls from +4.91 to +0.30 bp; 2% of orders, missed at about 212 bp each, carry it. Taker stays the cost model of the Kraken legs |
| Venue rule pages, 10 Oct 2025 (`reader_squeeze_adl.md`) | Hyperliquid's ADL page, fetched and read verbatim. Binance's and Gate's pages refused my fetch; their quotes came through a summarising fetch | Hyperliquid ranks winners by "(mark_price / entry_price) * (notional_position / account_value)" and closes them "at the previous mark price". Binance ranks by PnL% × effective leverage and closes at the bankruptcy price; Gate ranks by Return % / MMR (not byte-checked) | **Step 3 (my inference):** the venues that rank by leverage put a leg held at leverage 1-2 at the back of the queue. So for the stake (leverage ≤ 1.5) the jump is the losing leg's liquidation and the venue's failure, not ADL. The 10 Oct 2025 cascade (Chitra, arXiv 2512.01112, as the reader quotes it, not checked by me: about $2.1bn liquidated in 12 minutes; 34,983 ADL executions on Hyperliquid) is the stress case to replay on held highs and lows. The lab replayed it on 2026-11-23 (`stake_dhl_20261123.md:186-221`) and read Hyperliquid's ADL on 11-26 (`room_20261126/hl_incidents.md`), before this reader ran |

**The breadth sweep (four families).** Every candidate came back with a prior of 0.03-0.3 and either no data held or a
cost of the same size as the gross:
- **Rates:** Treasury auction concessions (NY Fed SR 299, abstract only), TLT held, P 0.10. Euro index extension: rule
  text unread, no data. €STR reporting-day turns: a cost, not income.
- **DeFi rates:** most of the family is already done (R412, R413, R483, R488). Left: a Boros floor-band split on
  Hyperliquid, data held, about an hour, small value.
- **Plumbing:** ETF creation mode at the 16:00 New York NAV (extends M304), no flow data held. The R529 "conflict" it
  flagged is already settled in `label_caveats.md` (FAIL).
- **Options:** covered-call ETP funds' weekly sales (Amplify BAGY prospectus); AUM not found; US-listed.

None beats finishing the carry chain, whose base rate is 0.55. The register gains the three rows that change a
decision: MK1 (maker fragility), J1 (stress replay on 10 Oct 2025) and KE1 (the structure of level errors in the
joint sizing).

## 8. Step 4 restated by the readings (my arithmetic, `scripts/stake_kelly.py`, 11 tests)
- **What the readings say together.** For a stake fixed in advance, log growth is linear in the true level. So
  year-to-year swings of the level do not lower expected growth by themselves. Three things do:
  - the error in the estimate of the level (Kan-Zhou's c*, now `stake_kelly.kz_scale`; its simulation test checks the
    quadratic approximation of growth, not exact log growth). c* = t²/(t² + 1) in the true t, and 1 − 1/t̂² is its
    estimate from the measured t̂ (`docs/SIZING_EVIDENCE.md:73-76`): one rule, not two;
  - the jumps: a venue failing is modelled; a leg liquidated or deleveraged (ADL) is not, in `stake_kelly.py`;
  - the variance term at leverage.
  Thorp's eq. 8.2 on the daily covariance belongs to the third, and is the smallest of the three here.
- **For Kraken + Hyperliquid** (the only pair the December mapping would stake), at leverage 1.5:

  | Level at 1x | Recovery after a failure | Stake (share of the money set aside) | Gain over the 4.13% bill |
  |---|---|---|---|
  | 22.0% (R525 in sample, 2025-12..2026-09; `gap_breadth_v1/FINDINGS.md:31`) | 0 / 47% | 1.00 / 1.00 | +22.9 / +26.2 %/yr |
  | 7.5% (R535, Oct-Nov at 1x) | 0 / 47% | 0.79 / 1.00 | +1.3 / +4.4 %/yr |
  | 6.0% (the December page's §1: about 1% a month, halved) | 0 / 47% | 0.26 / 1.00 | +0.1 / +2.2 %/yr |
  | 3.5% (R535 at 3x) | either | 0 | 0 |

  The Kan-Zhou factor does not bind until a level SD of about 27 points (the critic's computation), because the
  pair's daily SD is only 3.3-3.4% a year at 1x. **The venue failure binds,** at any level near the autumn's. The
  in-sample 22% is not the forward level: the monthly level at 1x fell to +8.4%/yr in October and +2.5% in the first
  17 days of November (`gap_breadth_ext_v1/results/pair_daily_net_1x.csv`).
- **The break-even:** 5.55% a year at 1x and real cost (4.23% with recovery), written into the December page before
  any read. **Corrected after the critic** (`room_20261203/critic_chain_s7s8.md`; the December page's addendum
  12-03b):
  - the bar ranges over 3.8-7.9% across the closure model's inputs (Kraken's coin count, recovery 31-63%), and down
    to about 3.0% at a top-tier count (four failures in about 260 venue-years, recovery near 75%; mostly news,
    `room_20261203/reader_venue_failures.md`);
  - a 30-day read's standard error is about 9.5 points a year (NW lag 5-20: 9.3-9.8; the SD of eleven 30-day blocks:
    9.7), 6.6-6.9 at 60 days. A December read cannot place the level on either side of the bar. Expected log growth
    is linear in the level, so the stake follows the posterior mean, which a 30-day read moves by about 0.2 of its
    surprise (prior SD of 5 points assumed);
  - a venue failure goes through the 25% stop. The drawdown rule (Grossman-Zhou; Cherny-Obłój p.22, checked on the
    page image) scales the stake by the cushion above the floor but assumes no jumps. With a jump, a loss cap D holds
    only if each venue's deposit × (1 − recovery) ≤ D (`room_20261203/reader_drawdown.md`).
- **For the three forward pairs as one basket** (`BASES["3 forward pairs"]`, in-sample 6.67% at 1x), any haircut of
  0.37-0.56 leaves the stake at 0 under the venue model, except at leverage 2 with 47% recovery and a haircut of 0.5 or more. The basket's Deribit and Bitfinex pairs dilute it, and the
  December mapping already stakes Kraken + Hyperliquid only.
- **So step 4 needs no new covariance model yet.** Its decisive input is the forward level at real cost, which the
  December reads deliver, together with the recovery assumption. KE1 stays open but drops in value: a joint sizing
  matters only once a second book clears the bar.
