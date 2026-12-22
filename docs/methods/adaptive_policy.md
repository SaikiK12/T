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
- **Why firms can learn and we mostly cannot:** B. An edge of one result a day and τ/s = 0.05 that lives 90 days is known at 12%; with 1,000 independent results a day it would be known at 93%.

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
| **e. relearn the slopes of 8 to 14 signals all the time, against learning them once** | **DYN1, M600, below** | on price, learning wins every hour; on what is really cashed, it does not |
| f. choose among many books (`lab/policy.py`, planned 10-19 as `adaptive_selection_v1`) | never run | open |
| g. a deep model updated each day, on order-book data | never run: no such data held | open; its edge per trade must first beat the fee |

## DYN1: learned once against always learning (committed in ae1da83c6 before the read, `scripts/learnability.py days` and `hours`)
862 Binance perps, delisted ones included, October 2020 to September 2026. Static: slopes learned before 2022 and never changed. Dynamic: slopes relearned at every step with half-lives of 30 to 365 days
(7 to 180 days for hours). Same signals, coins and book: half long, half short, one of capital in all. Read from 2022.

| Next… | Static, gross bp a day (t) | Dynamic (t) | Dynamic − static (t) | Traded a day (dynamic), × capital | Dynamic net of 5 bp a side |
|---|---|---|---|---|---|
| day, price, 100 coins | +4.0 (1.7) | +5.6 (2.3) | +1.5 (0.6) | 0.58 | +2.7, price only |
| day, funding received | +9.5 (12.2) | +9.2 (12.1) | −0.3 (−5.3) | 0.29 | funding only, the price risk is not hedged |
| hour, price, 50 coins | +12.0 (3.0) | **+24.7 (7.4)** | **+12.7 (3.5)** | 19.3 | **−71.9** |

- **The hourly static rule kept 12% of what it made on the days it was learned on** (103.8, then 12.0). The shorter the memory, the better: 26.2 with 7 days, 20.1 with 180. By the day it is the reverse: 3.0 with 30 days, 6.9 with 180.
- **The forecasts:** F597 (day, t ≥ 2) no; F598 (day, slow book net t ≥ 2) no, 1.72; F599 (funding, less than 10% added) yes; F600 (hour, t ≥ 2) yes; F601 (hour, slow book above zero after fees) no, −2.2.
- **The formula did not tell the two scales apart in advance.** Fitted before 2022, L was 0.46 by the day and 0.36 by the hour; fitted after, 0.07 and 0.91, which fits what happened. It explains, it did not predict.

### Diagnosis, written after the read (`scripts/learnability.py fees`, and the third target of `days`)
- **The dynamic rule had not been told about the funding bill.** It earned on price and paid about 5 bp a day of funding. Taught on price less funding, its lead on what is really cashed shrinks: +7.7 bp a day at the close (t 2.2),
  +4.5 one hour later (t 1.0), −4.3 at the next hour's average price (t −1.9). By the day it loses: −3.2 (t −1.2).
- **On price alone the lead holds**, slopes learned on price less funding, at 4, 8 and 24 hours of slowing and for the three ways of filling (t 2.2 to 3.5). So the edges do move and can be followed; following them did not raise the total.
- **The wall is the fee.** Filled at the next hour's average price, both rules earn 1.6 to 1.7 bp per dollar traded, funding included: before fees, a little more than the 1.19 bp of Flow Traders. It pays 0.24 bp of fees per euro traded; a retail taker pays about 5.
  Slowing the book to 8 hours raises it to 2.1 bp at best. Nothing here is positive at 5 bp a side.
- **The daily static rule on price less funding made +5.8 bp a day after 5 bp a side (t 2.4)**, by year +7.9, −1.0, +7.3, +10.2, +3.9: 1.15 € a day on 2,000 €, beside 0.24 for cash. **4.3 of the 5.8 are the funding received** (t 11, 94% of days positive); price gives 1.5 (t 0.6).
  Skew −0.5, best month +17.4% (17% of the total), worst −9.7%, deepest fall 22%; +2.8 one day late, +2.1 at three times the cost. Seen after the read, one of 21 lines: a lead, not a result.
  It cannot be settled soon: at the same pace, 90 fresh days would give a t of 0.5, and a t of 2 takes 3.4 years.

### The same number on the lab's own payer (described on 2026-12-22, no trade rule, Kiro's daily series `experiments/a_carrypool_fwd/power/pair_daily.csv.gz`, days to 2026-09-30)
For each pair of venues, how much of the moving part of its daily level could be known, by the likelihood of `fit_edge` (rough: see its bias above):

| Read from | Kraken > Hyperliquid (273 days) | Median of the 28 pairs |
|---|---|---|
| the whole gain of the day, prices included | L 0.06, 3% known at best | 0% |
| the funding received alone | L 4.8, 53% known at best | 71% |

**So the belief must be fed with the payment, not with the profit and loss:** the payment is nearly free of noise, the gain is buried under the gap between two venues' prices. R275's rule already does this, with a 14-day mean of the funding.

## What is retained
1. A static rule survives where somebody is bound by contract to pay, and fades where it reads price habits. "No static strategy works" is half right.
2. Learning is worth its trades only when L is large and the gain per dollar traded exceeds the fee. Compute both before making a rule adaptive.
3. An adaptive rule learns what it is shown: the target is the whole bill (price, funding, fee), never price alone.
4. Our hourly edge per dollar traded, before fees, is of the size of the firms'. What separates us is the price of one trade (about twenty times theirs), then the number of independent bets.

## Rungs not climbed, by value
1. **Lower the price of a trade.** The same hourly book with resting orders looks closed for us, by division and not by a test: Kiro measured that the price moves 1.4 bp against an order one second after its fill on Binance,
   for 0.2 to 0.8 bp of half-spread earned (R700), so with a 2 bp maker fee a side costs about 2.6 to 3.2 bp, above the 1.7 earned; on Lighter, with no fee, an unhedged fill loses 1.9 to 3.7 bp (R702). R514 and R546, due in January, read
   patient orders held for hours, on Kraken: that is the open version.
2. **Teach the model the fee** (trade only when the forecast exceeds it: Gârleanu and Pedersen's partial trading), then judge on coins and venues that DYN1 never read.
3. `lab/policy.py`'s choice among the lab's own books.

## Weakest links
The panel had been read by many earlier tests, one signal at a time. Hourly closes are last trades, so part of the close-to-close gain is the bounce between bid and ask; the next hour's average price removes it but assumes that one trades like the crowd during that hour.
No market impact is charged. One half of the coins are small and new. Five basis points is Binance's public taker fee, not what the owner's venue charges.
