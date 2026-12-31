# Method dossiers: one file per method, read before its next test

Owner, 2026-12-02: "bien trop sûr de tes démarches… pas assez ambitieux sur chacune des méthodes… pas assez précis…
lire des livres dessus… les retenir". CLAUDE.md rule 16 and L080.

A method is a ladder of versions, from the cheapest that runs to the most precise the field knows. A result names
its rung, and a null closes that rung only. Each dossier holds:
1. **The original source**, read in full, with its exact definition, sign conventions and units, and what its own
   evidence does and does not show.
2. **The best book or paper on the mechanism**, read in full, with the one equation or table that matters copied and
   checked on the page.
3. **The field's precise variants**: what practitioners and the best papers actually compute.
4. **Every lab test**: its id, target, horizon, venue, model choices and verdict, with the path to its FINDINGS.
5. **The ladder**: each rung, whether it was climbed (and by which test), the data it needs (held or its source), and
   the next rung to climb.
6. **What is retained**: one line per thing learned, so that a compressed memory finds it here.

The open step reads the dossier of the method at hand, and a message to the owner never calls a method "closed" until
its dossier shows the field's best version tested, or says why it cannot be.

| Method | Dossier | Rungs climbed / known | Next rung |
|---|---|---|---|
| House, LP and market-maker vaults (HLP, LLP, LIT+LLP, GMX GM, JLP) | vaults.md (not written yet) | 3 of 7 (a–c); **clears 1.52 bp/day in 2026** (`1.97–2.96 bp/day`) | d: multi-house crash-correlation matrix & joint DD; f: vault + stress-dislocation barbell to hedge cascade tail (`LLP −5.35%`) |
| Positioning, crowd divergence and orderflow (Book B `top_vs_crowd`, Book A, X2, OFI) | flow.md (not written yet) | 2 of 7 (a–b); **Book B neglected OOS survivor** (`+16.27–17.60 bp/day at 3x` holdout, `+19.20 bp/day` at +1h delay) | b/c: decide Book B standalone on clean forward gate-1 (R200/R215/R451/R458) & port Binance signal → Hyperliquid/Lighter 0-fee execution; d: component decomposition |
| Closed-market oracle fades, weekend gaps and calendar flows (B3, B2, Asian/US, Ondo W1, TLT EOM) | [calendar_weekend.md](calendar_weekend.md) | 2 of 7 (a–b), c in progress (`B3 +22–52 bp/wknd`, `B2 +33.3 bp/wknd at 3x`) | c: real-book executable spread check (`claude-xyz-books.yml`); d: Ondo 24/5 vs 24/7 mint-gate; e: cross-venue weekend parity arb (xyz vs Lighter) |
| Forced flows, settlement hops, unlocks and stress dislocations | forced_flows.md (not written yet) | 2 of 6 (a debunked, b `+15.8 bp/hop at 3x`), c partial (`+2.86%/event`, −40% tail) | d: multi-crash (2021–2026) PREREG of cross-venue stress-dislocation convergence (`+176.7 bp` median / `+508.5 bp` mean on 2025-10-10 `open[+1h]`); e: M304 ETF 15:00–16:00 fix; c: cliff unlocks with stops |
| Selling a coin before insiders receive their tokens (R265, R286, R1412) | [token_unlocks.md](token_unlocks.md) | 1 of 5 (2026-12-25): a, every cliff, failed on reserved dates | b: large against volume, frozen as R1412, read at its 20th and 45th event |
| Rights that come with a take-over (CVR), bought through the share on the last day (R1413) | [takeover_rights.md](takeover_rights.md) | 1 of 4 (2026-12-25: PAYS on one list, fragile) | 1b: the deals that list does not hold (paused) |
| Funding carry on perpetual futures (and dated futures, settlement hops) | [carry.md](carry.md) | 7 of 14 (a–f, i); g in discovery; h on Kraken: R513's saving not reproduced on executions (R545 ARTIFACT); at 1 h open until the 00:00 book is rebuilt; R546 re-reads R514 | a forward paper lane of the NW re-choice at taker cost (R542 CLEARS_CASH at $250); C1 KuCoin resting orders (now verified L088-clean); g: HMRW's exact convergence rule on 2024–26 at maker cost; j: interest-term fair value |
| Adaptive policy: a rule that keeps learning (online, Bayesian filter) against a rule learned once | [adaptive_policy.md](adaptive_policy.md) | 5 of 7 (a-e, 2026-12-22): by the hour, learning helps on the price at two fills of three, not clearly on what is cashed; the fee decides | f: choose among the lab's own books: the Bayesian allocator is built ([allocator](../reviews/allocator_20261222.md)), its first real decision comes after R509's look of 2027-02-17; g: a deep model on order-book data, not held |
| Selling volatility: an option sold, its price hedged away, held to the end | [volatility_sale.md](volatility_sale.md) | 3 of 7 (a-c, 2026-12-24): R409's rule on BTC and ETH, then on SOL and XRP at the hedge cost of a venue without fees (R592) | d: the whole strip of strikes; e: a bought far option that caps the loss |
| Rulebook: for each decision, the best rule somebody measured, with the names | [decision_rules.md](decision_rules.md) | the field read for 13 decisions (2026-12-22); R576 (six decisions on 201 published strategies) and R577 (eight ways to hold the stock market) read 2026-12-23: no rule on past gains beats changing nothing; R580 (six regions outside America, read 2026-12-23): believing the strongest original record wins, the optimised split does not; a formula says what an in-or-out rule must know | the same order on the lab's own crypto candidates; rules on volatility for the strategies (daily data, 252 MB, not downloaded) |
| Fund shares sold under the value of what they own (property funds, trusts) | [fund_discounts.md](fund_discounts.md) | 2 of 4 (2026-12-23): Germany read in the paper, ten French wind-ups counted by a scout | d: every French fund that bought back shares after they traded under value; c: the live case, forecasts F638 to F640 |
| Twin prices: one company, two listed shares; hold the one that is cheap against its habit | [twin_prices.md](twin_prices.md) | 1 of 5 (2026-12-23): a, no short sale, R581 | b: the dear class sold short, needs the cost of borrowing by line; c: orders that wait inside the spread |
| Dealer gamma (GEX) and signed option flow | [gex.md](gex.md) | 5 of 14 (a–e), f in part | h: signed flow to implied and realized volatility (Alexander et al.'s target), mixed with gamma; g: the hedging venue (Deribit futures, not held); j: zero-gamma flip distance |
| Same-day trend on stock indices (hold with the day's move, close every evening) | [same_day_trend.md](same_day_trend.md) | 3 of 6 (2026-12-22): last hour (R528), Bitcoin (R203), the published rule on its own years (M587) | R572: the months after the paper, and the DAX and FTSE |
| Following the large sliced orders that traders announce on Hyperliquid (R1445, R1446) | [announced_orders.md](announced_orders.md) | 1 of 3 (2026-12-31): a, one minute after the start, read twice, gone | b: the other side at the end, too irregular for three months; c: the first seconds |
| Pre-announcement premium on the S&P 500 future (FM1) | [preannouncement.md](preannouncement.md) | 0 of 4 (started 2026-12-18) | b: Hu-Pan-Wang-Zhu out of sample, NFP/ISM/GDP 2018-06..2026-11 (ES bars to re-pull) |
| Redeemable tokens sold under their redemption value (LSTs, LRTs): buy from sellers in a hurry, redeem after the queue | [redemption_discounts.md](redemption_discounts.md) | 2 of 7 (a-b, 2026-12-24): aggregator ratios failed (R885, L1); stETH's executable discount prices a day of waiting at 0.12 bp | c: executable quotes on 12 LSTs/LRTs at 1/10/100 ETH with redemption paths and incidents (REDEEMDATA, running); d: a frozen buy-and-redeem book |
| Pendle principal tokens held to maturity (GE2, M508) | [pendle_pt.md](pendle_pt.md) | 0 of 3 (started 2026-12-09) | a: listed markets as an upper bound; b: every factory market, failures rebuilt on-chain (decisive); c: the forward recorder's markets |
| Cross-sectional factors, microstructure, charts and ML meta-labeling | xsec_micro.md (not written yet) | 4 of 7 (a–c **CLOSED**: charts 0/20, naive taker micro 0/7, weekly straddles cost-killed; d ran with `factors.rs` NW-t bug, now fixed) | d: re-check low-turnover liquidity-tier residuals (M017/M178) on fixed engine; e: cross-venue Binance→Lighter/HL zero-fee OFI; f: multi-book leg netting (M2) |

