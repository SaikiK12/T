# Adaptive policy: a strategy that keeps learning (dossier, opened 2026-12-22)

**In one line:** the source of the gain must be understood, the size of the gain of the day can be learned, and both are worth nothing below the cost of one trade.

## The owner's thought, in technical words (2026-12-22, evening; the words are in `docs/OWNER_LEDGER.md`)
| What the owner said | The technical name | What it means for us |
|---|---|---|
| "une stratégie c'est c'est statique en fait" | a fixed function, position = f(data; θ) with θ frozen. It assumes *stationarity*: the law of the gains does not change | every backtest with one set of settings assumes it |
| "aucune stratégie statique ne marche" | *non-stationarity*, *concept drift*, *alpha decay* | true of our price patterns, false of gains written in a contract (measured below) |
| "il faut que nous-même. On comprenne de quoi va être prédit? L'avenir" (dictated) | a *structural* (generative) model, against a black-box predictor: who must trade, when, how much, at which price | the forecast bears on the cause (an order that must come), not on the price |
| "un nom pour une stratégie qui serait dynamique" | **adaptive policy** (*politique adaptative*): action = π(belief), the belief being updated by *Bayesian filtering* at every new result. In control theory: stochastic control under partial information (POMDP); in machine learning: *online learning* | the rule for updating is what stays fixed, not the settings |
| "Comment marche Jane Street?… C'est basé sur des algorithmes" | *market making* and *statistical arbitrage*: a fair value recomputed all the time, a spread around it, a stock of positions kept small, and a very large number of small bets (*breadth*) | their edge per euro traded is tiny; see the next table |
| "peut-être que eux ils ont pas de frais" | *cost per unit traded* against *edge per unit traded* | they do pay fees, a fifth to a third of their trading income (Flow Traders 20%, Virtu 32%); but per euro traded that is 0.24 bp for Flow Traders, against about 5 bp for a retail taker |

## The formula: when can an edge be learned at all?
An edge m moves around its mean m̄ with a standard deviation τ and a half-life of H days. It is seen only through B results a day of standard deviation s. The best linear tracker (Kalman-Bucy, steady state) knows at best the share

  **c(L) = 1 − (√(1 + 2L) − 1)/L of the moving part, with L = B · H · (τ/s)² / ln 2** (no unit), and its best memory is a half-life of **H / √(1 + 2L)**.

- Derivation: with k = ln 2/H, the error variance P solves −2kP + 2kτ² − P²B/s² = 0; divide by kτ² and take the positive root. The tracker forgets at the rate k√(1 + 2L).
- Checked by simulation, five cases, within 0.02 (`scripts/learnability.py certify`). The estimator of H and τ/s is rough: it reads 80 days where the truth is 320.
- **Three regimes.** L small: only m̄ pays, so understanding who pays is everything. L large: learning pays. In both, a trade is worth making only if what is known exceeds the cost of the trade.
- **Why firms can learn and we mostly cannot:** B. An edge of one result a day and τ/s = 0.05 that lives 90 days is known at 12%; with 1,000 independent results a day it would be known at 92%.

## What the firms publish (read 2026-12-22; "snippet" means that the page itself was not read)
| Firm | Figure | Source |
|---|---|---|
| Flow Traders, 2025 | on €6,702bn traded: gross trading income €798.2m = **1.19 bp per euro traded**; fees €158.5m = **0.24 bp**; financing and other €153.9m; kept €485.8m = 0.72 bp (consolidated income statement) | [annual report](https://flowtraders.com/media/itid3d0e/flow-traders-annual-report-2025.pdf) |
| Virtu, 2025 | trading income $2,436.7m; brokerage, exchange, clearing and order-flow payments $769.8m | [Q4 release](https://www.barchart.com/press-releases/37293138/virtu-announces-fourth-quarter-2025-results) |
| XTX, 2025 | £3.93bn of revenue ([press](https://www.financemagnates.com/forex/brokers/xtx-markets-revenue-rises-43-to-393-billion-in-2025/)), "$250bn daily traded volume", 25,000+ GPUs ([site](https://www.xtxmarkets.com/)): about 0.8 bp per dollar traded, assuming 1.32 $/£ and 260 days | page and press |
| XTX, on its models | "The signal changes over time (nonstationarity)"; the edge is "usually tiny and fleeting" | [2026 deck](https://www.banqueducanada.ca/wp-content/uploads/2026/04/Use-of-Artificial-Intelligence-in-Market-Making-XTX-Markets-020326.pdf) |
| Jane Street, on its data | "regime-y", "frequent structural changes", "our own actions influence the data"; its 2024 contest names "non-stationary time series, and sudden shifts" | [machine-learning page](https://www.janestreet.com/join-jane-street/machine-learning/), [contest](https://www.kaggle.com/competitions/jane-street-real-time-market-data-forecasting/overview) |
| A competitor in that contest | one weight update each new day: score 0.0190 against 0.0112 without it | [solution](https://github.com/evgeniavolkova/kagglejanestreet/blob/master/solution.md) |
| Renaissance, 2014 | "profitable only slightly more often than not" | [Senate statement](https://www.hsgac.senate.gov/wp-content/uploads/imo/media/doc/STMT%20-%20Renaissance%20(July%2022%202014).pdf) |

Kiro wrote the same restatement the same evening, with the theory of market making, the lab's own figures and the missing piece, an allocator across strategies
([dynamic_strategy_20261222.md](../reviews/dynamic_strategy_20261222.md)). This dossier holds the formula and the test.

No firm document that we reached says how often its models are retrained. Not read: SEC filings (refused here), exchange rebate schedules, the Millennium complaint.

## What the lab has tested
| Rung | Test | Result |
|---|---|---|
| a. switch a book off by regime | R233 `experiments/regime_v1/FINDINGS.md` | NULL: no regime to switch off; choosing by regime added 0.12 of Sharpe and lost at twice the cost |
| b. filter one gap (Kalman band) | R549's gap, 126 settings, on seen data (`docs/reviews/room_20261206/math_switching.md` on the branch `claude/futures-reading-20261203`) | nothing survives; "a per-coin gap mean estimated on past data hurts" |
| c. thresholds computed from the gap's dynamics | R565 | PASS, but the calculation adds nothing over a plain threshold (CEQ5) |
| d. choose the best pairs every Monday | R600 (Kiro) | 12 to 13% a year over the bill in history, −7% on the sealed quarter for the chosen cell: NULL |
| **e. relearn the slopes of 8 to 14 signals all the time, against learning them once** | **DYN1, M600, below** | on the price, by the hour, learning wins at two fills out of three; on what is cashed, no lead is established |
| f. choose among the lab's own books | a Bayesian allocator, 2026-12-22 (`docs/reviews/allocator_20261222.md`, `lab/allocator.py`; `lab/policy.py`, planned 10-19, was never run) | built, no live gain to show yet: 100% cash today; its first real decision is after R509's look of 2027-02-17 |
| g. a deep model updated each day, on order-book data | never run: no such data held | open; its edge per trade must first beat the fee |

## DYN1: learned once against always learning (committed in ae1da83c6 before the read, `scripts/learnability.py days` and `hours`)
862 Binance perps, delisted ones included, October 2020 to September 2026. Static: slopes learned before 2022 and never changed. Dynamic: slopes relearned at every step with half-lives of 30 to 365 days
(7 to 180 days for hours). Same signals, coins and book: half long, half short, one of capital in all. Read from 2022.

| Next… | Static, gross bp a day (t) | Dynamic (t) | Dynamic − static (t) | Traded a day (dynamic), × capital | Dynamic net of 5 bp a side |
|---|---|---|---|---|---|
| day, price, 100 coins | +4.0 (1.7) | +5.6 (2.3) | +1.5 (0.6) | 0.58 | +2.7, price only |
| day, funding received | +9.5 (12.2) | +9.2 (12.1) | −0.3 (−5.3) | 0.29 | funding only, the price risk is not hedged |
| hour, price, 50 coins | +12.0 (3.0) | **+24.7 (7.4)** | **+12.7 (3.5)** | 19.3 | **−71.9** |

- **This table fills every order at the hour's last trade. The hourly gap depends on that** (diagnosis below): a critic rebuilt the three hourly numbers with an independent book and regression (11.97, 24.73, +12.75) and showed that the gap disappears at another price.
- **The static rules kept little of what they made on the days they were learned on:** 4.0 of 15.1 by the day, 12.0 of 103.8 by the hour. Part of that is fitting, part is decay; this test cannot separate them.
- **The best memory:** by the hour the shortest (26.2 with 7 days, 20.1 with 180), by the day a long one (3.0 with 30 days, 6.9 with 180).
- **The forecasts:** F597 (day, t ≥ 2) no; F598 (day, slow book net t ≥ 2) no, 1.72; F599 (funding, less than 10% added) yes; F600 (hour, t ≥ 2) yes; F601 (hour, slow book above zero after fees) no, −2.2.
- **The kill conditions written before:** the hypothesis is not killed (hourly t 3.5), nor is its use (the daily slow book makes +3.3 a day after 5 bp a side, price only, t 1.7).
- **The formula did not tell the two scales apart in advance.** Fitted before 2022, L was 0.46 by the day and 0.36 by the hour; after, 0.07 and 0.91. The daily half-life sits on the shortest value of the grid (5 days), so those L are rough.

### Diagnosis, written after the read (`scripts/learnability.py fees`, and the third target of `days`; every output in [adaptive_policy_outputs.txt](adaptive_policy_outputs.txt))
Hourly book, orders decided at the end of hour t, bp of capital a day (t):

| Filled at | Static, price | Dynamic, price | Gap, price | Gap, funding included | Same gap, slopes taught on price less funding | Fee a side that eats all (static, dynamic) |
|---|---|---|---|---|---|---|
| the last trade of hour t | +12.0 (3.0) | +24.7 (7.4) | +12.7 (3.5) | +5.7 (1.6) | +7.7 (2.2) | 0.5, 1.0 |
| the last trade of hour t + 1 | +4.5 (1.3) | +19.8 (6.5) | +15.3 (3.2) | +2.5 (0.5) | +4.5 (1.0) | 0.5, 0.8 |
| the average price of hour t + 1 | +42.9 (11.5) | +44.4 (13.3) | +1.5 (0.6) | −5.6 (−2.2) | −4.3 (−1.9) | 1.6, 1.7 |

- **On price, learning wins clearly at two fills out of three.** At the average price the static rule does as well, and it does not fade (+38 in 2022, +78 in 2026). In a book slowed to 4, 8 or 24 hours the lead on price holds at the three fills (t 2.8 to 4.2).
- **On what is cashed, no lead is established.** The dynamic rule earned on price and paid about 5.5 bp a day of funding, which the static one received. With funding counted, the gap is +5.7, +2.5 and −5.6; taught on price less funding, +7.7, +4.5 and −4.3.
  By the day, taught the same way, learning loses: −3.2 (t −1.2).
- **The average price is another trade, not a cleaner measure.** The critic split the static book: from the last trade to the next hour's average it loses 38 bp a day, then regains 50 by the end of that hour. The gain sits in the path inside the hour, and nobody has shown that we could trade at that average.
- **The wall is the fee.** Per dollar traded, funding included, the rules earn 0.5 to 1.7 bp before fees: the size of Flow Traders' 1.19. It pays 0.24 bp of fees per euro traded; a retail taker pays about 5.
  Slowing the book raises that to 2.4 bp at best. No hourly book here is positive at 5 bp a side.
- **The daily static rule on price less funding made +5.8 bp a day after 5 bp a side (t 2.4)**, by year +7.9, −1.0, +7.3, +10.2, +3.9: 1.15 € a day on 2,000 €, beside 0.24 for cash. Funding brings 4.3 (t 11), price 3.3 before fees, fees take 1.8.
  54% of days are positive, skew −0.5, best month +17.4% (17% of the total), worst −9.7%, deepest fall 22%; +2.8 one day late, +2.1 at three times the cost. The price leg alone falls 42% at its worst. Seen after the read among 42 daily lines: a lead, not a result.
  It cannot be settled soon: at the same pace, 90 fresh days would give a t of 0.5, and a t of 2 takes 3.4 years.

### The same number on the lab's own payer (described on 2026-12-22, no trade rule, Kiro's daily series `experiments/a_carrypool_fwd/power/pair_daily.csv.gz`, days to 2026-09-30)
For each pair of venues, how much of the moving part of its daily level could be known, by the likelihood of `fit_edge` (rough: see its bias above):

| Read from | Kraken > Hyperliquid (273 days) | Median of the 28 pairs |
|---|---|---|
| the whole gain of the day, prices included | L 0.06, 3% known at best | 0% |
| the funding received alone | L 4.8, 53% known at best (half-life at the grid's floor, 5 days) | 71% |

**So the belief must be fed with the payment, not with the profit and loss:** the payment is nearly free of noise, the gain is buried under the moves between two venues' prices. R275's rule already does this, with a 14-day mean of the funding.

## What is retained
1. "No static strategy works" is too strong here: a frozen rule collected the funding as well as a learning one for five years (t 12). What dies is most of what a rule showed on the days it was fitted on: a quarter of it was left by the day (two fifths with the funding counted), an eighth by the hour.
2. A large L says that an edge can be known, not that learning beats a frozen rule: funding has the largest L of the table and learning added nothing, because the same signals kept the same signs. Learning pays when the slopes themselves move.
3. An adaptive rule learns what it is shown: a price rule is taught the whole bill (price, funding), never the price alone.
4. A gap between two rules is given at three fills before it is believed: this one goes from +12.7 to +1.5 with the price at which the order is filled.
5. What separates us from the firms is first the price of one trade, about twenty times theirs, then the number of independent bets.

## Rungs not climbed, by value
1. **Lower the price of a trade.** The same hourly book with resting orders looks closed for us, by division and not by a test: Kiro measured that the price moves 1.4 bp against an order one second after its fill on Binance,
   for 0.2 to 0.8 bp of half-spread earned (R700), so with a 2 bp maker fee a side costs about 2.6 to 3.2 bp, above the 1.7 earned at best; on Lighter, with no fee, an unhedged fill loses 1.9 to 3.7 bp (R702). R514 and R546, due in January, read
   patient orders held for hours, on Kraken: that is the open version.
2. **Teach the model the fee** (trade only when the forecast exceeds it: Gârleanu and Pedersen's partial trading), then judge on coins and venues that DYN1 never read.
3. `lab/policy.py`'s choice among the lab's own books.

**2026-12-24, rung 2 climbed once (R589, [findings](../../experiments/zero_fee_book_v1/FINDINGS.md)):** 21 minute signals on five coins, a limit set by the cost, a venue without commission. +4.46 bp a day
(error 2.28) from 2024 to September 2026, nothing since July 2025. Relearned less fixed: +2.50 (t 1.05), mostly because it trades a quarter as much; in 2026 the fixed one did better. The fee was a wall, not the only one: the gain at
that speed is not seen any more on the largest coins.

## Weakest links
The panel had been read by many earlier tests, one signal at a time. The hourly result depends on the fill, and the order book inside the hour is not held, so the bounce between bid and ask is not measured. At the last-trade fill, ten coins make 53% of the
static hourly gain and 24% of the dynamic one, and without its best 1% of days the static rule makes 7.5 instead of 12.0 (critic). No market impact is charged. Five basis points is Binance's public taker fee, not what the owner's venue charges.
