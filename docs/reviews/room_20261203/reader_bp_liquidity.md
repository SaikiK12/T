# Reader report: Brunnermeier and Pedersen on margin spirals (2009) and predatory trading (2005)

Room 2026-12-03, reader bp_liquidity. Reader: Haiku 5.5. Corpus (extracted text, `pdftotext` without `-layout`): `.../scratchpad/room_20261203/reader_bp_liquidity/corpus/`. Page cites: "p. X [PDF n]" = printed page, then author-copy PDF page index. For the 2005 paper, printed page = JF pagination (verified from page headers on the rendered pages).

## What I read

| # | Source and copy | Read | Not read or not checked |
|---|---|---|---|
| 1 | Brunnermeier and Pedersen, "Market Liquidity and Funding Liquidity", NBER WP 12939 (Feb 2007 text), https://www.nber.org/system/files/working_papers/w12939/w12939.pdf (48 PDF pages). The RFS 2009 text was not used, so RFS proposition numbers may differ. | Introduction; Sec. 2 (financing, margins, eq. 1); Sec. 3 (margins, Props 1-2); Sec. 4 (fragility and spirals, Props 3-4, eq. 23-24, Prop 4 proof sentence); start of Sec. 5; Conclusion ("New Testable Predictions"). Rendered and read PDF pages 28 (Prop 4 equations). | Full main text not read: Sec. 1 literature, Sec. 5 Props 5-6 and proofs, Secs. 6-7 numerical and extensions, most appendix. |
| 2 | Brunnermeier and Pedersen, "Predatory Trading", J. Finance 60(4), 2005, https://www.princeton.edu/~markus/research/papers/predatory_trading.pdf (author copy, 40 PDF pages). | Abstract; Intro; Sec. I (model); Sec. III.A (Prop 1, Prop 2 statement and numerical example, rendered PDF page 14 to check the Prop 2 threshold); Prop 3 and Prop 4 statements; Sec. IV (Prop 5 text, Prop 6); Sec. V (Prop 7 start, rendered PDF page 23); Sec. VI.A (front-running); the disclosure passage of Sec. VI; the Prop 3 proof line. | Not read in full: Sec. III.B and the rest of Sec. IV, Sec. VI.B (batch auction), Sec. VII, Appendix B (noisy supply). The Prop 7 disclosed-case equation (eq. 23) is read from the text extraction only, not rendered. |

## A. Paper 1: funding constraint, margin spiral, loss spiral

A1. The constraint. The fund's margins across all positions cannot exceed its capital. Eq. (1), p. 9 [PDF 11]: "A hedge fund must finance all of its positions" and "the sum of all the margin requirements on long and short positions cannot exceed the hedge fund". Margin is the price minus the collateral value: "The difference between the price of the security and the collateral" (p. 9 [PDF 11]). Gains and losses are settled at the end of each period: "the hedge fund receives any gains (or pays any losses) that have occurred between t and t + 1" (p. 9 [PDF 11]). Margins can be reset during the trade: "The margin can be adjusted if the risk of the collateral has changed" (p. 9 [PDF 11]).

A2. Margin rules (the three cases the proofs use).
- Prop 1, informed financiers, "stabilizing margins" (p. 19 [PDF 21]): "Proposition 1 (Stabilizing Margins and the Cushioning Effect)". Long margin is max{sigma_bar + theta_bar |dv| + Lambda, 0}. The statement: "illiquidity reduces margins for speculators who buy low and" (p. 19 [PDF 21]).
- Prop 2, uninformed financiers as the prior of a liquidity shock goes to 0, "destabilizing margins" (p. 20 [PDF 22]): margin m = sigma_bar + theta_bar |dp|, eq. (22). Statement: "Margins are increasing in price volatility and illiquidity shocks can increase margins." (p. 20 [PDF 22]).
- The numerical example uses "a VaR with π = 1%" (p. 21 [PDF 23]).

A3. Fragility, Prop 3 (p. 21 [PDF 23]). Informed case (i): "the market is fragile at time 1 if" x0 is large enough. Uninformed case (ii): "With uninformed financiers, the market is fragile at time 1 if" x0 is large or the ARCH parameter theta is large and the prior a of a liquidity shock is small.

A4. Spirals, Prop 4 (p. 25-26 [PDF 27-28]). Part (ii), for selling pressure Z1, x1 > 0, gives the price sensitivity to wealth shocks as eq. (23): dp1/deta1 = 1 / [ (2/(gamma sigma2^2)) m1+ + (dm1+/dp1) x1 - x0 ]; for buying pressure, eq. (24). I read the rendered page 28 to check the layout; the extraction interleaves the two equations. The spiral conditions, as the paper states them: "A margin spiral arises if" the margin derivative dm+/dp1 < 0 or dm-/dp1 > 0, "which happens with positive probability if" "speculators are uninformed and a is small enough" (p. 26 [PDF 28]). The loss spiral: "A loss spiral arises if speculators" hold a previous position "is in the opposite direction as the demand pressure", that is x0 Z1 > 0 (p. 26 [PDF 28]). The informed case has dm/dp = ±1, so the margins are stabilizing: "margins are stabilizing" (proof, p. 39 [PDF 41]). The paper also says that the two spirals together exceed the sum of their separate effects: "Interestingly, the total effect of a margin spiral" (p. 27 [PDF 29]).

A5. The paper's listed empirical predictions (Conclusion, p. 35-36 [PDF 37-38]). The paper states them in words, with no numeric sign tests.
- Margins: "in times of liquidity crisis, margins increase in such markets", and "margins should co-move with" illiquidity (p. 35 [PDF 37]). Caveat: in markets where financiers cannot be informed.
- Capital shock: "an exogenous shock to speculator capital should lead to a reduction in market liquidity" (p. 36 [PDF 38]). Suggested test: "a clean test of the model would be to identify exogenous capital shocks" (p. 36 [PDF 38]).
- Non-linearity: "a marginal change in capital has a small effect when speculators are far from their constraints" (p. 36 [PDF 38]).
- Commonality: "a measure of speculator capital tightness should help explain the empirical comovement of market liquidity" (p. 36 [PDF 38]).
- Cross-section: "the sensitivity of margins and market liquidity to speculator capital is larger for securities that are risky and illiquid on average" (p. 36 [PDF 38]).
- Skew: "speculators are predicted to have negatively skewed returns" (p. 36 [PDF 38]).
- Policy: "central banks can help mitigate market liquidity problems by controlling funding liquidity" (p. 36 [PDF 38]).

## B. Two offsetting positions financed separately

Paper facts:
- B1. Eq. (1) sums the margins over all positions with no netting term (p. 9 [PDF 11], quoted in A1).
- B2. Cross-margining lowers the total margin when risks offset: "This leads to a lower total margin if the risks of the various positions are partially offsetting." (p. 10 [PDF 12]). The paper's example is a spread trade: "the margin/haircut of a jointly financed spread trade is smaller than the sum of the margins of the long and short bonds" (p. 10 [PDF 12]).
- B3. The paper's caveats: "a large hedge fund finances its trades using several brokers" (p. 10 [PDF 12]). Netting also fails when stress scenarios are built on perfect correlation: "if the margin requirement relies on assumed stress scenarios in which the securities are perfectly correlated" and "then the portfolio margin constraint coincides with position-by-position margins" (p. 10 [PDF 12]).

Inference (mine, not the paper's):
- B-i. Eq. (1) is a fund-level constraint, so a gain on one leg raises W_t. That helps only if the cash can reach the account that pays the other leg's margin. With legs at different venues (the lab's case), the constraint binds per venue, and the gain on one venue does not pay the margin on the other. The lab's cross-margin is per account, which nets legs only inside one venue. The carry pair spans two venues, so no netting is available.
- B-ii. Under Prop 2's form, margin rises with the absolute move, whichever direction the price goes (p. 20 [PDF 22]). A squeeze that moves the coin's price therefore raises both legs' margins, while the hedge offsets only the profit and loss. The paper derives this for one security, not for two venues, so the two-venue version is an extension.
- B-iii. Spiral direction per leg. Applying Prop 4's sign conditions leg by leg: the long leg is spiral-prone when its margin rises as its price falls (dm+/dp < 0), and the short leg when its margin rises as its price rises (dm-/dp > 0) (p. 26 [PDF 28]). A two-sided squeeze can switch on both legs at once.
- B-iv. Loss spiral per leg. The paper's loss term uses the position in one security, and x0 is the position in that security. If each venue's leg is a separate security, a delta-neutral pair can still carry a loss term, because the paper does not net legs in that term. This is an extension the paper does not model.
- B-v. Capacity. Margin capacity is the gross margin over legs and venues, not the net delta. A pair at 1x per leg uses about the sum of two margins, even at zero net exposure.

## C. Paper 2: price path around a forced seller

C1. The claim. Abstract (JF p. 1825 [PDF 1]): "others also sell and subsequently buy back the asset", with "This leads to price overshooting and a reduced liquidation value for the distressed trader."

C2. Single predator, Prop 1 (JF p. 1835 [PDF 11]). The distressed trader sells at a constant speed A/I for tau periods. The predator "sells as fast as he can without incurring temporary impact costs", then buys back. Price path, eq. (18), with an overshoot below the new equilibrium: "The predatory trader would like to" front-run, and "After the distressed trader is done selling, the predatory trader starts buying until he is at his capacity" (JF p. 1835 [PDF 11]). The predator buys back at the end: "the predator buys back in the end" (JF p. 1835 [PDF 11]).

C3. Numerical example (JF p. 1836 [PDF 12]). The price falls with both traders selling, then "the price recovers to 110", and "Hence, there is a price overshooting of 10 points."

C4. Several predators, Prop 2 (JF p. 1838 [PDF 14]). "In the unique symmetric equilibrium with Ip" (Ip >= 2), each distressed trader sells at a constant speed; each predator sells, then buys back before the distressed traders finish. I read the threshold from the rendered page: x(t0) >= (Ip-1)/(I-1) x̄. The text states the mechanism: "predators trade off these incentives by selling for a while and then start buying back before the distressed traders have finished their liquidation" (JF p. 1838 [PDF 14]).

C5. Role of the number of predators.
- Prop 3 (JF p. 1839 [PDF 15]): "The price overshooting is lower if there are more predators since more predators behave more competitively". Limit: "(iii) approaches zero as Ip approaches infinity". The proof gives the overshoot size as "the difference between the lowest price (which is achieved at time t0 + τ ) and the new equilibrium price is" x̄ I^d/(I-1) (appendix, JF p. 1857 [PDF 33]).
- Intro (JF p. 1826 [PDF 2]): "predation is most fierce if there are few predators".
- Prop 4 (JF p. 1842 [PDF 18]): "The more traders are expected to be in distress, the harder it is to survive."
- Prop 6 (JF p. 1847 [PDF 23]): with many predators the distressed liquidation value stays strictly below the orderly value.

C6. Role of transparency. The paper has three channels.
- (a) Information in the model. "In our perfect information setting, all traders know how the equilibrium will play out" (JF p. 1845 [PDF 21]). With noisy prices, predation can misfire: "A trader might start selling shares not knowing when the price decline stops" (JF p. 1845 [PDF 21]).
- (b) Observability of actions, an assumption: "Assuming that the strategic traders can perfectly observe" the others' actions (JF p. 1833 [PDF 9]).
- (c) Disclosure of positions, Prop 7 (JF p. 1848 [PDF 24]): "If agents anticipate that their position will be disclosed when in distress, then they choose smaller initial positions", because "predators will prey more fiercely". The undisclosed formula with I > 2 is eq. (22), x(t0) = (1 - pi/I) x̄. The disclosed or I = 2 case is eq. (23), x(t0) = (1 - pi/(I-1)) x̄, read from the text extraction only.
- (d) Policy reading (JF p. 1849 [PDF 25]): "The risk of predation is reduced if the disclosure pertains only to portfolio characteristics and not to specific positions", and "any disclosed information should be dispersed as broadly as possible".
- Sunshine trading (JF p. 1847 [PDF 23]): "the announcement of a distressed liquidation will cause the other traders to compete for the shares".
- Front-running (JF p. 1849 [PDF 25]): "front-running makes predation even more profitable".

Reading for the lab: a public liquidation price is closest to channel (c). The paper's disclosure result is about the initial position size, not about the timing of the trough. Its trough and buy-back timing comes from the known liquidation schedule (C2-C4), which on-chain liquidation prices would reveal. This is an inference.

## D. My proposal (labelled as mine, at most 15 lines)

1. Prediction (Hyperliquid, from paper 2 Props 2-3 and Prop 7). For a coin where a large account's public liquidation price lies within 1% of the mark: (a) the signed taker flow of other accounts (buys minus sells) in the 5 minutes before the first liquidation fill is negative against matched windows; (b) the mid-price 60 minutes after the last fill is above the fill price; (c) the rebound in (b) is larger in windows with fewer distinct active takers (Prop 3's "more predators" channel). Sign: (a) negative, (b) positive, (c) negative in the number of takers. Kill: no rebound against matched controls. Data columns: ts_ms, coin, px, sz, side, taker_addr (hashed), is_liquidation, liquidated_addr (hashed), liq_px, liq_sz, mark_px, open_interest, n_distinct_takers_5m, best_bid, best_ask, bid_sz, ask_sz. The lab context says positions and liquidation prices are public on-chain; I did not check the data endpoint.
2. Sizing rule (paper 1, Prop 2 form). Per venue v, sum over legs l of x_l x m_l,stress must stay below kappa x W_v, where m_l,stress = sigma_bar_l + theta_bar_l |dp_stress| and sigma_bar = sigma Phi^-1(1 - pi), with pi = 1% (the paper's example, p. 21 [PDF 23]). Net delta does not enter. kappa = 0.5 is my assumption (the lab's half-Kelly limit). |dp_stress| is the coin's largest one-minute move in the last 90 days (assumed window). Columns: per venue and coin, 1-minute mark, realized volatility, the venue's margin table per asset, account equity, position per leg, liquidation price, funding paid.

## Quotes to verify

- Eq. (1) layout and the sum form (p. 9 [PDF 11]): check the displayed equation, not the extraction.
- Prop 4 eq. (23)-(24) (p. 26 [PDF 28]): checked on the rendered page; the extraction interleaves them.
- Prop 2 threshold (JF p. 1838 [PDF 14]): read from the rendered page.
- Prop 7 eq. (23) (JF p. 1848-1849 [PDF 24-25]): read from the extraction only, not rendered.
- The NBER vs RFS numbering of the 2009 propositions: all proposition numbers are NBER WP 12939 numbers.
- Items B-i to B-v are my inference, not the paper's. The paper's Props 1-4 cover one security, not two venues.
