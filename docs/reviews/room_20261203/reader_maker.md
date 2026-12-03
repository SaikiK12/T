# Reader report: maker fill vs adverse selection (Albers et al.) and limit-order liquidation (Gueant et al.)

Room 2026-12-03, reader/maker. Scratch and corpus: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203/reader_maker/corpus/` (`albers_2502.18625.txt`, `gueant_1106.3279.txt`).

Convention: "p." is the PDF page index (pdftotext form-feed count). In the main text it matched the printed folio in the cases I checked (e.g. the conclusion is on p.36 in both).

## What I read

| # | Source | Where | Copy used | What I read |
|---|---|---|---|---|
| 1 | Albers, Cucuringu, Howison, Shestopaloff, "The Market Maker's Dilemma: Navigating the Fill Probability vs. Post-Fill Returns Trade-Off" | arXiv:2502.18625v2 (v2 dated 23 Nov 2025). Title and id confirmed with the arXiv API (search `ti:"market maker's dilemma"`, 1 hit). | arxiv.org/pdf/2502.18625v2, 46 PDF pages incl. appendix | Main text pp.1-36 read in full (sections 1-8). Section 7.4 (feature importance) skimmed. Appendix pp.37-46 (Table 5 coefficients) not read. |
| 2 | Gueant, Lehalle, Fernandez Tapia, "Optimal Portfolio Liquidation with Limit Orders" | arXiv:1106.3279v6 (19 Jul 2012). Title matches the brief. | arxiv.org/pdf/1106.3279, 25 PDF pages | Sections 1-5 read in full, incl. Props 1-5 statements and backtest section. Proofs (from p.19 on) not read. Props 1, Thm 1 and Prop 2 equations checked on rendered page images (p.5, p.8), and the whole ODE system re-solved numerically (section "Gueant checks" below). |

Other sources: none. No shadow libraries; both copies are from arXiv.

---

## A. Paper 1: Albers et al. (arXiv:2502.18625v2)

**Data (p.1, p.9, p.10).**
- Live experiment on the Binance USDT-margined BTC perpetual, "Using data from a live trading experiment on the Binance Bitcoin perpetual" (p.1).
- Continuous mode: "We ran our experiment for one week, from February 12 to 19, 2024" (p.9). 232,897 minimum-sized maker orders, "of which 127,051 filled, and 105,846 were" cancelled unfilled (p.9).
- Periodic mode (orders every 10 s): 21-31 Aug 2024, 172,800 orders, 95,998 filled (p.10). Paper says results "were essentially identical" (p.10).
- Market: "The tick size is 0.1 USD, or approximately 0.03 bp" (p.10). Spread "virtually always one tick wide" (p.2 and p.10). Fees: "the taker fee is 1.5 bp and the maker fee is" -0.5 bp, a rebate (p.10). Analysis assumes "we assume the best possible trading fees" (p.10).
- Latency is neglected: "we treat latency as being negligible" (p.11). Latency is said to inflate results (footnote 14, p.23).
- Depth of book: L2 only, aggregated per level. The queue-position data come from Binance's public trade feed, where "for every taker order, the exchange publishes all corresponding maker fills" (p.17). L3 "is not available on the main cryptocurrency exchanges" (p.16).
- Scope: touch only. "We focus exclusively on those maker orders posted at the top level" (p.7). "The analysis of maker orders posted at deeper levels in the LOB requires" different tools and is out of scope (p.7).

**Fill probability: definition and measurement.**
- An order fills when a taker reaches it. It is cancelled "if and only if a price change left them posted at a deeper level in the book" (p.2). So the fill event is defined within the touch-holding episode, with no fixed horizon.
- Liquidity ahead LA_t(o) and queue position QP_t(o) = LA_t/(LA_t+LB_t) (p.7-8, definitions only; the paper says the L2 data cannot give LA_t precisely, p.15-16).
- Empirical fill probability is binned on initial near-side queue Q^near and opposite queue Q^opp (20 equal-width bins up to the 99th percentile) and smoothed by Delaunay interpolation (p.13-14, Fig. 4, p.14).
- "The plot reveals that fill probability decreases with" the near-side queue and increases with the opposite-side queue (p.13). "as low as 30%. Conversely, the fill probability exceeds 90% when the near-side queue" is small and the opposite queue large (p.15, i.e. "as low as 30%" for large near / small opposite).
- OLS on the surface, eq. (fill regression, p.15): z = b0 + b1 Q^near + b2 Q^opp + b3 imb + e, queues normalised by their 99th percentile. Coefficients b0 = 0.5649, b1 = 0.0159, b2 = 0.1013, b3 = -0.3166 (p.15). "The model achieves an R2 of 0.946" (p.15). Q^opp is not significant at 5% (p=0.065, p.15).
- Imbalance, eq. (1), p.7: imb_t = (B_t - A_t)/(B_t + A_t).
- Caveat on fill probability: "This is largely a cancellation effect" (p.4). Lokin and Yu report under 2% against 50% here, because real makers cancel and this sample does not (p.4).

**Fill probability vs distance from the touch and vs time horizon.** Not in the paper. Touch only (A6, A7). No fill-vs-distance curve, no fill-vs-time curve. The only horizon is the markout horizon in section 5-6. I did not invent one.

**Post-fill return (adverse selection).**
- Price drift eq. (2), p.9: signed microprice return when the midprice is unchanged, in bp, from the post time to the fill time.
- Markout, Table 1 and p.17: "in basis points by comparing the limit price of the filled order with the midprice one second after" (p.17), fill excluded rebate.
- Table 1 (p.19), average markout by queue bin, bp (front = queue position 0-0.1, back = 0.75-1):
  - large near / small opposite: front -0.058, back -0.775 (quoted, p.17: "an average return of -0.775 bp").
  - large near / large opposite: front -0.296, back -1.157.
  - small near / small opposite: front -0.562, back -0.677.
  - small near / large opposite: front -0.539, back -0.763.
- Markout at 5 s, all terminal states (fill or cancel), Fig. 11, p.20: "Figure 11 demonstrates the relationship" and returns are measured "five seconds into the future". "our empirical data does show a negative expected return of approximately" -0.8 bp, or -0.3 bp net of rebate (p.20).
- Mechanical statement, p.2: "First, maker orders face execution uncertainty" and adverse selection. Fill probability conditioned on the immediate mid move is 0 if the move is positive and 1 if zero or negative (p.20).

**Main finding in their words.** "a fundamental trade-off: a negative correlation between maker" fill likelihood and post-fill returns (p.1). Front-of-queue fills in a large near-side queue with a small opposite queue have positive returns; back-of-queue fills are negative (Table 1, p.19; text p.17).

**Model / formula they fit.**
- OLS fill-probability surface (p.15, above).
- Logistic regression for "reversals" (eq. p.26): P(phi(o)=1) = 1/(1+exp(a0 + sum a_i x_i)), 173 features known at submission (p.27), orders with predicted fill above 80% (p.26). Reversal base rate: "only about 15% of orders are reversals" (p.28).
- Strategies: naive maker MM (p.21-22), imbalance strategies (p.23), Balanced-Inventory with a reversal threshold (p.28-31).
- Results: naive MM "incurs an average loss of 0.44 basis points per roundtrip" (net of rebates) (p.30) with "The Sharpe ratio improves from -109 for the naive strategy to 11.97" for LR at threshold 0.24 (p.30). "the average return (0.71) constitutes a significant improvement over the naive strategy" (p.30). Paper caveat: "It is important to note that the impressive Sharpe ratio is" unlikely to hold for larger orders, and it assumes the best rebate (p.30-31).
- Conclusion (p.36): "the strategy is slightly profitable with min-sized orders and assuming low fees" and "those profits are likely not scalable".

## B. Does Albers say anything about net saving of a resting order vs a market order?

No. The paper never computes a maker-vs-taker net saving after adverse selection and non-fill. What it says:
- The qualitative case for makers: "are a more cost-effective way to execute trades than taker orders" is stated and then qualified by "However, they also come with two notable disadvantages" (p.2). Makers "enjoy a low exchange fee (or even receive a rebate), while" takers pay more (p.12).
- Market orders "fill with probability 1" (p.2), so the non-fill cost is absent for takers.
- The only taker-vs-maker net numbers are for strategies, not for a cost comparison: "paying the taker fee on each leg of the roundtrip erodes its profitability completely" (p.23).
- Maker strategies fail mainly through fill probability and adverse selection: "The maker strategies are primarily undermined by fill probability" (p.23).

My own arithmetic, labelled as mine, from the paper's numbers and not its claim: at 1 tick (about 0.03 bp, p.10) the spread is negligible, so a taker fill costs about 1.5 bp in fee. A maker fill saves the 1.5 bp taker-fee gap plus the 0.5 bp rebate (2.0 bp difference). Against the average -0.8 bp (-0.3 bp net) 5-s drift on p.20, a resting fill would still beat a taker fill on Binance on average. This does not carry over to the lab: its measured thin-leg market cost is 141.8 bp (Gate, $5k) and 4.9-8.2 bp per leg-side saved on Kraken thin perps (from the brief, not checked here). A one-tick spread is not a thin leg.

## C. Paper 2: Gueant, Lehalle, Fernandez Tapia (arXiv:1106.3279v6)

**Model in plain words.**
- One stock, reference price S_t = mid, dS = mu dt + sigma dW (p.3, "We suppose that the reference price of the stock"). Trader must sell q0 shares by T, posting ask S + delta^a (p.3-4).
- Fills are a Poisson process with intensity lambda(delta) = A exp(-k delta) (p.4). "This means that the lower the order price, the faster it will be executed." (p.4). Fills are therefore a function of distance from the reference price only, not a queue.
- Cash dX = (S + delta) dN (p.4). Objective: sup E[-exp(-gamma(X_T + q_T(S_T - b)))] (p.4), CARA with "absolute risk aversion characterizing the trader" (p.4). b is a cost per share for the remaining inventory at T (p.4 and footnote 10). No market impact, no queue, no legging: one asset.
- Limit orders only: "Since we use limit orders, no execution cost is incurred in our model" (p.2). Risk: "since the broker does not know when his orders are going to be executed" (p.2).

**Optimal quote (equations, numbers checked on page images).**
- Prop 1 (p.5): for each q, w'_q(t) = (alpha q^2 - beta q) w_q(t) - eta w_{q-1}(t), with w_q(T) = exp(-k q b), w_0 = 1, alpha = (k/2) gamma sigma^2, beta = k mu, eta = A (1 + gamma/k)^(-(1 + k/gamma)). Value function u = -exp(-gamma(x+qs)) w_q(t)^(-gamma/k). Note the exponent of eta is -(1 + k/gamma), as in the rendered image; the alternative (1 + gamma/k) does not reproduce the paper's tables (see checks).
- Thm 1 (p.5, "the optimal ask quote can be expressed as"): delta^{a*}(t,q) = (1/k) ln( w_q(t)/w_{q-1}(t) ) + (1/gamma) ln(1 + gamma/k).

**Asymptotic closed form (Prop 2, p.8).**
- The printed Prop 2 display (p.8) reads, as an image: lim_{T->inf} delta^{a*}(0,q) = (1/k) ln( A / (1 + (gamma/k) alpha q^2 - beta q) ) and, in a second form, (1/k) ln( A / (k + gamma(0.5 gamma sigma^2 q^2 - mu q)) ). Both give about -7.68 and -3.66 at q=1 for sigma=0.3, mu=0, A=0.1, k=0.3, gamma=0.05. The ODE of Prop 1, solved with T = 20000 s, gives 16.147 at q=1. **So the printed display does not match the paper's own Prop 1 and Thm 1.**
- Correct limit, from Prop 2's own product for lim w_q(0) = eta^q/q! prod_j 1/(alpha j - beta) (p.8) inserted in Thm 1 (my algebra, checked numerically): lim_{T->inf} delta^{a*}(0,q) = (1/k) ln( A / ((1 + gamma/k)(alpha q^2 - beta q)) ). With mu = 0 this is (1/k) ln( 2A / ((k + gamma) gamma sigma^2 q^2) ).
- Values, mu=0, sigma=0.3, A=0.1, k=0.3, gamma=0.05, T->inf: q=1..6: 16.147, 11.526, 8.823, 6.905, 5.417, 4.202 (ODE, T=20000 s; closed form agrees to 4 dp).
- Condition for convergence, p.7: mu < (1/2) gamma sigma^2 (equivalently alpha > beta, footnote 13 p.8). With mu = 0 it holds for any gamma, sigma > 0 (footnote 12, p.7).

**Dependence on risk aversion, volatility, A, k (from the closed form with mu=0; my reading, consistent with the paper's text on p.8).**
- sigma: decreasing, as -(2/k) ln sigma. Paper: "As far as volatility is concerned, an increase in" sigma "corresponds to an increase in price risk" (p.8).
- A: increasing. Paper: "Now, as A increases, the asymptotic quote increases." (p.8).
- gamma: decreasing (through (k+gamma) gamma sigma^2 in the denominator). Paper: "Finally, the asymptotic quote decreases as the risk" aversion increases (p.8).
- k: when the quote is positive, decreasing: d/dk = -L/k^2 - 1/(k(k+gamma)) < 0 where L = ln(2A/((k+gamma)gamma sigma^2 q^2)) > 0. Paper's same claim, p.8, "the asymptotic quote is a decreasing function of k". Note the paper's warning: for negative quotes the sign of k's effect reverses (footnote 15, p.8).
- q: decreasing. Paper: "the asymptotic quote is obviously a decreasing function of the number" of shares (p.8).
- b: no effect on the T->inf limit (p.8: "One also has to notice that the asymptotic quote does not depend on the liquidation cost b.").

**Near the deadline.**
- As t -> T with fixed q, quotes go to a q-independent value: "the optimal quotes tend to the same value that depend on the liquidation cost b" (p.6), i.e. delta^{a*}(T,q) = -b + (1/gamma) ln(1 + gamma/k) (p.6, displayed).
- With b=3, gamma=0.05, k=0.3 (Fig. 1 parameters): -3 + 3.083 = 0.083 ticks (my arithmetic). Fig. 1 (p.5) shows all curves converging near 0 at 300 s.
- Before the deadline, quotes fall monotonically with time remaining: "lower his quotes as the time horizon gets closer" (p.6).
- Negative quotes appear when liquidation is large relative to the time left. The paper's advice: "In practice, one should not use a liquidation model that only involves limit orders" when the volume requires market orders from the start (p.6). If a negative quote appears late, "sending a market order (with thus guaranteed execution)" is an approximation, which "ignores transaction costs associated to market orders" (p.6, footnote 11).
- b -> infinity (Prop 5, pp.9-10): quotes have "no lower bound" (p.10). The paper says this is "a worst case" for the model.

**Backtests (section 5, pp.14-16). Caution for the lab.**
- "we assumed that our orders were entirely filled when a trade occurred at or above the ask price quoted" (p.14). No queue priority: "In the backtests we do not deal with quantity and priority issues in the order books" (p.15, footnote 23).
- A and k set from the spread, off-model: "A and k have to depend at least on the market bid-ask spread" (p.14). gamma is chosen by hand, not calibrated: "We decided in our backtests to assign" gamma a value so that the first quote is about 1 (p.14; paraphrase of the sentence that follows, not quoted).
- The only maker-vs-market comparison is qualitative: "far better than a market order (even ignoring execution costs)" (p.16). No number.
- Passive market impact is not modelled: "no explicit model of what could be called" passive market impact (p.18).

**Gueant checks (my script, scratchpad `gueant_check.py`, `gueant_tables.py`, `gueant_asym.py`).** Backward RK4 solve of the Prop 1 system with the Thm 1 quote reproduces the printed tables at 4 dp:
- Table 1 (T=300 s, sigma 0.3, mu 0, A 0.1, k 0.3, gamma 0.05, b 3), q=1..6: 10.6095, 7.8737, 6.1299, 4.8082, 3.728, 2.8073. Reproduced exactly.
- Table 2 (sigma=0): 10.9538, 8.6482, 7.3019 (q=1..3); (sigma=0.6): 9.6493, 6.0262, 3.6874. Reproduced.
- Table 3 (A=0.05): 8.4128, 5.6704, 3.9199. Reproduced.
- Table 4 (k=0.2): 15.8107, 11.9076, 9.4656; (k=0.4): 7.941, 5.7972, 4.4144. Reproduced.
- The alternative eta exponent (1 + gamma/k) gives 13.5375 at q=1 and fails. So eq. Prop 1 (p.5) as rendered is right.

---

## D. My proposal (labelled mine; uses only the quoted material and the brief)

1. Treat each leg as a Gueant-style one-asset problem with a hard deadline: the 00:00 UTC rebalance is the T. Set b = the measured taker cost on that leg at that size (book walk plus taker fee), so that the deadline quote -b + (1/gamma) ln(1+gamma/k) (p.6) is the fallback price, and a resting order never costs more than the taker path.
2. Do not use Gueant's fill rate. It has no queue (G19 and G22, p.14-15). Estimate fill intensity per venue and per distance from the touch from the lab's own resting orders (Albers measured only the touch, A6-A7).
3. Use Albers' fill regression form (A17-A18, p.15) on near and opposite queue as the fill probability at submission, re-fitted per venue. Its coefficients are BTC-only and not transferable.
4. Post-fill cost per leg = expected markout at 1 s and 5 s by queue bin (Albers Table 1 structure, p.19-20), not the one-sided Gueant drift.
5. Legging: neither paper models two legs. Add a term for the time gap between the first and second leg fill, E[|mid move over the gap|] times size, estimated from our own two-leg data.
6. Net saving of a maker entry vs taker entry (bp) = (taker cost - maker fee) - E[markout | fill] x P(fill by deadline) - P(no fill) x (taker cost - fallback cost) - legging term. Only the first two terms are quoted; the rest is mine.
7. Data needed (one row per order): venue, symbol, leg, side, submit_ts_utc, limit_px, best_bid, best_ask, mid_at_submit, near_qty, opp_qty, qty_ahead (if the venue exposes it), order_size, status (filled/cancelled/expired), cancel_ts, cancel_reason, fill_ts, fill_px, fill_qty, mid_at_fill, mid_+1s, mid_+5s, fee_bp_paid, taker_cost_bp_at_submit, deadline_ts, other_leg_fill_ts, venue_fee_tier.
8. Smallest test: place minimum-size resting orders on one thin leg for a week, at the touch and one tick deeper, with cancel-on-move, and log the columns above. This mirrors Albers' continuous mode (A8-A9, p.9).

---

## What I did not read or check

- Albers: appendix (pp.37-46, Table 5 coefficients and Appendix A histograms), section 7.4 feature importance (only skimmed), the exact figures 4-11 (read as text and captions only).
- Gueant: proofs (pp.19-25), Prop 4-5 proofs, the figure backtests (text only).
- I did not verify any venue numbers in the brief (R498, R513, Gate 34.9 bp / 141.8 bp, Kraken 4.9-8.2 bp). Section D uses them as given.
- Albers' L2 data description: I did not check whether Binance's public feed gives queue positions for all venues; the paper only says it works for Binance (p.17).

## Quotes to verify

Each quote is exact in the corpus text (whitespace-normalised, so line breaks may differ). Page = PDF page.

| ID | p. | Quote |
|---|---|---|
| A1 | 1 | a fundamental trade-off: a negative correlation between maker |
| A2 | 2 | were canceled if and only if a price change left them posted at a deeper level in the book |
| A3 | 2 | are a more cost-effective way to execute trades than taker orders |
| A4 | 2 | First, maker orders face execution uncertainty |
| A5 | 4 | This is largely a cancellation effect |
| A6 | 7 | We focus exclusively on those maker orders posted at the top level |
| A7 | 7 | The analysis of maker orders posted at deeper levels in the LOB requires |
| A8 | 9 | We ran our experiment for one week, from February 12 to 19, 2024 |
| A9 | 9 | of which 127,051 filled, and 105,846 were |
| A10 | 10 | The tick size is 0.1 USD, or approximately 0.03 bp |
| A11 | 10 | the taker fee is 1.5 bp and the maker fee is |
| A12 | 10 | we assume the best possible trading fees |
| A13 | 11 | we treat latency as being negligible |
| A14 | 12 | maker orders enjoy a low exchange fee (or even receive a rebate), while |
| A15 | 13 | The plot reveals that fill probability decreases with |
| A16 | 15 | as low as 30%. Conversely, the fill probability exceeds 90% when the near-side queue |
| A17 | 15 | The estimated coefficients are |
| A18 | 15 | The model achieves an R2 of 0.946 |
| A19 | 16 | not available on the main cryptocurrency exchanges |
| A20 | 17 | in basis points by comparing the limit price of the filled order with the midprice one second after |
| A21 | 17 | an average return of −0.775 bp |
| A22 | 17 | as reflected in the average value of |
| A23 | 20 | Figure 11 demonstrates the relationship |
| A24 | 20 | our empirical data does show a negative expected return of approximately |
| A25 | 20 | maker orders are either likely to fill but with a negative |
| A26 | 22 | The naive market making strategy is thus a recipe for poverty |
| A27 | 23 | paying the taker fee on each leg of the roundtrip erodes its profitability completely |
| A28 | 30 | The naive strategy incurs an average loss of 0.44 basis points per roundtrip |
| A29 | 30 | The Sharpe ratio improves from −109 for the naive strategy to 11.97 |
| A30 | 30 | It is important to note that the impressive Sharpe ratio is |
| A31 | 36 | the strategy is slightly profitable with min-sized orders and assuming low fees |
| A32 | 36 | The data that support the findings of this study were collected by the authors |
| G1 | 2 | since the broker does not know when his orders are going to be executed |
| G2 | 2 | Since we use limit orders, no execution cost is incurred in our model |
| G3 | 3 | We consider a trader who has to liquidate a portfolio containing a large quantity |
| G4 | 3 | moves as a brownian motion with a drift |
| G5 | 4 | This means that the lower the order price, the faster it will be executed. |
| G6 | 4 | absolute risk aversion characterizing the trader |
| G7 | 5 | the optimal ask quote can be expressed as |
| G8 | 6 | tend to the same value that depend on the liquidation cost b |
| G9 | 6 | lower his quotes as the time horizon gets closer |
| G10 | 6 | In practice, one should not use a liquidation model that only involves limit orders |
| G11 | 6 | this ad hoc approximation ignores transaction costs associated to market orders |
| G12 | 7 | We are in fact going to prove that |
| G13 | 8 | Now, as A increases, the asymptotic quote increases. |
| G14 | 8 | the asymptotic quote is obviously a decreasing function of the number |
| G15 | 8 | As far as volatility is concerned, an increase in |
| G16 | 8 | Finally, the asymptotic quote decreases as the risk |
| G17 | 8 | One also has to notice that the asymptotic quote does not depend on the liquidation cost b. |
| G18 | 10 | there is no lower bound to the optimal quotes |
| G19 | 14 | we assumed that our orders were entirely filled when a trade occurred at or above the ask price quoted |
| G20 | 14 | A and k have to depend at least on the market bid-ask spread |
| G21 | 14 | We decided in our backtests to assign |
| G22 | 15 | In the backtests we do not deal with quantity and priority issues in the order books |
| G23 | 16 | far better than a market order (even ignoring execution costs) |
| G24 | 18 | no explicit model of what could be called |

Equation references (not quotes): Albers eq. (1) imbalance p.7; eq. (2) drift p.9; fill regression p.15; logistic reversal model p.26. Gueant Prop 1 and Thm 1 p.5; Prop 2 p.8; Prop 3 p.8-9; Props 4-5 pp.9-10.
