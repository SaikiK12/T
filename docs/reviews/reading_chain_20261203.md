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
| 1 | **Re-select the rule out of sample** (carry rung i, `docs/methods/carry.md:111`): each year, pick among R275's books on past data only (240 of the 560: the MEXC sets no longer reproduce, see `experiments/carry_reselect_v1/PREREG.md`), hold the pick next year, and measure the decay from in-sample to out-of-sample | Hastie-Tibshirani-Friedman, *Elements of Statistical Learning*, ch. 7 (§7.10.2, "the wrong and right way"); Efron-Hastie, *Computer Age Statistical Inference*, ch. 6-7 (James-Stein, empirical Bayes); López de Prado, pitfalls 3-10 | s, and the out-of-sample t that `SIZING_EVIDENCE.md:75` needs | held: R275's frozen spec, replayed by `engine/` with daily rows kept | none |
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
