# Capacity of the Kraken-long / Hyperliquid-short carry: measured taker impact on Kraken (2026-12-23)

**Résumé pour le propriétaire.** Sur Kraken Futures, le coût d'un ordre au marché grandit beaucoup moins vite avec la
taille que ne le prévoyait la loi en racine carrée de l'atlas (Y ≈ 1,28) : sur les pièces peu liquides, Y mesuré vaut 0,08
(IC95 0,02–0,14). L'impact ne limite donc pas ce carry entre 2 000 et 100 000 € : à 1x, l'excédent sur le cash passe
de 0,62 à 0,40 pb/jour entre 2 000 € et 100 000 €. Il ne tombe à zéro que vers 0,7 M€, et ce chiffre est une
extrapolation hors de l'échantillon. Ce qui décide, c'est le niveau du rendement, pas la taille : avec des coûts doublés,
l'excédent est déjà nul à 2 000 € en 1x. Un ordre « maker » côté Kraken ajoute environ 0,14 pb/jour. Nous n'avons pas
mesuré l'effet de nos propres positions sur le funding de Kraken, et c'est la vraie limite de capacité.

Descriptive measurement, no round id; it decides no edge. Method rows M1240 and M1232 (ATLAS-E's, unrun until now).
Code: `scripts/kraken_impact.py` (`analyze` rebuilds every number here in about 30 s), tests
`tests/test_kraken_impact.py` (14 KATs). Numbers: `docs/reviews/kraken_capacity_20261223/summary.json`, plus
`binned_mark.csv`, `capacity.csv`, `prediction.csv` and `m1232_coins.csv`. Data: `data/kraken_impact_20261223`
(`docs/provenance/kraken_impact_20261223.json`).

## Data (all Kraken rows before 2026-10-01)
- **Sample:** the 111 R275 coins (`experiments/xfund_eea_v1/symbols.csv`), 5 seeded random days per coin in
  2026-01..09 (seed 20261223). The brief suggested 20 days; the time budget allowed 5.
- **Executions:** Kraken's public `history/v3/market/<PF_>/executions`, at most 2,000 per coin-day counted from 00:00
  UTC. 172 of 555 coin-days hit that cap (86 liquid, 84 mid, 2 thin). That gives 526,966 executions and **390,556 taker
  orders** on 548 coin-days.
- **V and sigma:** from Kraken daily candles, over the 30 days before each sampled day: V is the mean USD volume, sigma
  the standard deviation of daily log returns. As a second source, the candle volume matches the Kraken analytics
  `trade-volume` (KRAKENWHY's folder) on 35,016 coin-days, median ratio 1.000.
- **Coin classes, fixed by the coin's median V before any fit:**

| Class | Median V | Coins | Taker orders | Calendar days | Class median V | Class median sigma |
|---|---|---|---|---|---|---|
| thin | below $250k | 54 | 66,592 | 164 | $76k | 4.4% |
| mid | $250k to $2M | 39 | 199,455 | 136 | $591k | 4.4% |
| liquid | $2M and above | 18 | 124,509 | 76 | $3.73M | 3.3% |

## Cost of one taker order
- **The measure:** cost = side × (fill VWAP / reference − 1), in bp, where side is +1 for a buy. The main reference is
  the Kraken mark price stamped on the order's first execution. The alternative is the trade mid: the midpoint of the
  last buyer-initiated and the last seller-initiated prints, both within 60 s (135,607 orders have one). The last print
  is also stored; it is biased low, because trade signs persist.
- **Best-quote replay (validation):** `replay_best_quotes` replays OrderPlaced, OrderUpdated and OrderCancelled events
  from a 10-minute warm-up on.
  - On the 19 taker orders it could score (ATOM 2026-05-12, GALA 2026-08-20), every first fill sat at the replayed
    touch. NEAR and XRP filled the 12-page cap before the warm-up ended; SAND printed no trade in its window.
  - The mark is not the mid. It sat 2.7 to 4.4 bp from the replayed mid (medians), and costs against the replayed mid
    came out about 2.3 bp above costs against the mark (3.3/3.7 against 0.9/1.5 bp).
  - So the mark leaves the slope Y almost unbiased, because a constant offset per coin goes into the coin intercept. It
    understates the level a, which is why the capacity curve is calibrated to R510 below.

## Fits: cost = a_coin + Y sigma (Q/V)^delta, coin fixed effects, CIs from 60 calendar-day bootstrap draws
| Class | Y at delta = 0.5 (CI95) | delta, grid 0.05-1.5 (CI95) | a, median coin | Y, trade-mid reference | Q/V, p99 |
|---|---|---|---|---|---|
| thin | **0.076** (0.020–0.139) | 0.60 (0.32–1.50) | 9.6 bp | 0.041 (−0.069–0.105) | 0.069 |
| mid | **0.082** (0.037–0.137) | 0.70 (0.17–0.80) | 5.0 bp | 0.094 (0.052–0.144) | 0.0085 |
| liquid | **0.200** (0.119–0.300) | 0.35 (0.10–0.50) | 1.9 bp | 0.248 (0.163–0.348) | 0.0021 |

- **Square root against linear:** δ = 0.5 beats δ = 1 in every class, but the residual sum of squares is lower by only
  0.06% (thin), 0.05% (mid) and 0.6% (liquid). The noise in the reference dominates single orders, so the exponent is
  weakly identified. The data are consistent with the literature's 0.5 and do not pin it down.
- **Against ATLAS-E (M1240):** Y = 1.28 sits far outside every class's CI. That value came from Binance one-minute
  aggregates of metaorders. This sample is single taker orders on Kraken, whose immediate cost is the book walk, and
  that matches how the carry trades: one order per leg-side.
- **Binned means, thin class (vs mark):** 7.8–8.1 bp for $49–67 orders, 11.6 bp at $428, 15.4 bp at $840 and 20.8 bp
  at $1,108 (Q/V 3–10%). The last is close to R510's 18.0 bp measured at a $1,000 walk on the coins it held
  (`experiments/xfund_eea_fast/FINDINGS.md:45`).
- **Measured against predicted at the owner's sizes.** One leg is stake × L / 40 (two accounts, 20 slots; 1.0699 $/€).
  On the thin class's median coin at 1x, the fit gives a + impact, before fee, against ATLAS-E's impact term alone:
  10.5 vs 15.0 bp at 2k € ($53 a leg), 11.6 vs 33.5 at 10k €, 12.8 vs 53.0 at 25k €, 14.1 vs 74.9 at 50k € and 15.9
  vs 105.9 at 100k € ($2,675). In ATLAS-E's own case ($2,500 on a $207k/day coin at 4% sigma) the measurement gives
  9.6 + 3.3 = 12.9 bp, against the 56 bp predicted.

## Hyperliquid legs (lower bound)
- **No historical tape is reachable.** `s3://hyperliquid-archive` and `hl-mainnet-node-data` answer HTTP 403
  "Requester Pays" to anonymous requests (`data/kraken_impact_20261223/hl_s3_status.json`), and `recentTrades` is too
  short. Daily `candleSnapshot` volumes before the cut are saved in `hl_candles/`.
- **Cost used:** HL l2Book walks from `data/allvenue_books/2026-12-21` (4 snapshots, 106 R275 coins; cost structure,
  not a funding series). The median cost against the mid, both sides, before fee, is 3.1 / 9.0 / 9.3 / 12.4 bp at $1k
  / $10k / $50k / $250k, with a half-spread of 1.6 bp. A static walk of the displayed book is a lower bound: R510
  measured 7.6 bp at $1,000 on its coins.

## Capacity curve (`capacity.csv`; `summary.json` → `capacity_calibrated`)
- **Turnover and fees:** R510's measured turnover, 33 Kraken and 35 HL leg-side records in 30 days (FINDINGS:45).
  Taker fees are 5 bp on Kraken and 4.5 bp on HL.
- **Gross carry,** with drag(S, L) = Σ_v n_v c_v(q) q / S and q = S L / 40: the posterior 1.69 bp/day (`research/allocator/allocation.json:48`) already nets R510's measured
  costs of 1.06 bp/day (funding 4.72 − fund_book 3.66, FINDINGS:18-19). So gross = L × (1.69 + 1.06), net = gross −
  drag, and cash is 1.22 bp/day (`allocation.json:5`).
- **Calibration (main case):** Kraken's level is set so that a $1,000 leg costs R510's 18.0 bp (a = 14.2 bp, thin slope
  Y = 0.076). HL is its walk + 4.5 bp, so that $1,000 costs 7.6 bp. The model's drag at R510's walk size is then
  0.99 bp/day at 1x, against 1.06 measured.

**Excess over cash, bp/day of the stake** (the "costs ×k" rows multiply spread and impact; fees are unchanged):

| Case | 2k € | 10k € | 25k € | 50k € | 100k € | Excess = 0 at |
|---|---|---|---|---|---|---|
| **1x, calibrated** | **0.62** | 0.59 | 0.56 | 0.50 | **0.40** | **≈ 0.74 M€** (extrapolated) |
| 1x, maker on Kraken (−4.91 bp per leg-side, R513) | 0.76 | 0.73 | 0.70 | 0.64 | 0.54 | ≈ 1.2 M€ |
| 1x, costs ×2 | −0.01 | −0.07 | −0.14 | −0.25 | −0.46 | 1.2 k€ |
| 1x, costs ×2, maker | 0.12 | 0.06 | 0.00 | −0.12 | −0.32 | 25 k€ |
| 1x, costs ×3 | −0.65 | −0.74 | −0.83 | −1.01 | −1.31 | none |
| **2x, calibrated** | **2.45** | 2.36 | 2.23 | 2.02 | **1.78** | ≈ 1.8 M€ |
| 2x, costs ×2 | 1.16 | 0.98 | 0.72 | 0.31 | −0.19 | 78 k€ |
| 2x, costs ×2, maker | 1.43 | 1.25 | 0.99 | 0.58 | 0.08 | 111 k€ |
| 2x, costs ×3 | −0.14 | −0.39 | −0.79 | −1.41 | −2.15 | below 2 k€ |
| 1x, ATLAS-E Y 1.28, calibrated a | 0.24 | −0.27 | −0.81 | −1.43 | −2.34 | 5 k€ |
| 2x, ATLAS-E Y 1.28, calibrated a | 1.35 | −0.09 | −1.65 | −3.46 | −5.97 | 9 k€ |

- **Other fits:** uncalibrated (a = 9.6 bp), 0.88 → 0.66 at 1x and zero at 1.75 M€. The book holds mostly thin coins.
- **Size costs little.** Going from 2k € to 50k € costs 0.12 bp/day at 1x and 0.43 bp/day at 2x. Every zero above
  100k € is an extrapolation: at 100k € and 1x a leg is $2,675, about the 99th percentile of thin-class taker orders
  ($2,742).
- **The level decides.** The stake's real limit is the level, not the size, as R510's doubled-cost line already showed
  (2.91 bp/day, t 1.75). The maker entry is worth about 0.14 bp/day at 1x, and it is fragile by MK1
  (`docs/reviews/open_questions.md:68`).

## M1232: do cheap-to-arbitrage coins compress first? (descriptive, seen data)
- **Set-up:** the gap is HL minus Kraken funding, summed per UTC day (bp/day per unit notional), on `allvenue_funding`
  rows before 2026-10-01 (filtered at read time). Compression is |mean gap, 2026-01..03| − |mean gap, 2026-07..09|, on
  106 coins. Arbitrage cost is the fitted Kraken cost of a $1,000 order, from each coin's own sigma and V.
- **Terciles of arbitrage cost:** mean |gap| in Q1 was 1.75, 6.26 and 19.86 bp/day (cheap, middle, costly), and the
  compression 0.20, 2.27 and 10.52.
- **Result:** Spearman(compression, cost) is +0.21: costly coins compressed more, but they started from gaps ten times
  larger. With the starting |gap| as a control (t 28.9), cost has −1.14 bp/day per sd (HC1 t −0.68), log V +1.66 (t 1.36).
- **Reading:** no sign that cheap coins compress first. Gaps shrink in proportion to their size, whatever the arbitrage
  cost. This is one 9-month cross-section on seen data, so it is not a test.

## Proposed allocator change (not applied)
- **Today:** in `lab/allocator.py`, the CARRY_KHL mean is size-free (`book_returns(b, base, leverage, m, v)`).
- **Proposal:** a mean per unit leverage that depends on size, m(S, L) = m + 1.06 − drag(S, L) / L, so that L ×
  m(S, L) = L(m + 1.06) − drag(S, L). The drag comes from `scripts/kraken_impact.cost_drag_bp_day` with the calibrated
  thin-class costs: Kraken 14.2 + 0.076 sigma √(q/V) + 5 bp, HL walk + 4.5 + 4.5 bp, turnover 33/30 and 35/30
  leg-sides a day.
- **Effect:** at 1x it raises m by 0.16 bp/day at 2k €, because the legs are smaller than R510's $1,000 walk, and by
  0.04 at 50k €. At 2x it changes m by +0.15 at 2k € and −0.07 at 50k €, per unit of leverage.

## What was not checked
- **Our own impact on funding:** the carry is paid by a few large Kraken shorts (KRAKENWHY). A size that moves the
  Kraken premium shrinks the edge itself. This is not measured, and it is the likely real limit.
- **Selection:** large taker orders are timed by their senders, so a scheduled order at 01:18 UTC may pay more. There
  is no time-of-day split.
- **Replay and HL:** the replay covers 19 orders on two windows, so the mark offset is not measured per coin. HL costs
  come from 4 book snapshots on 2026-12-21, not a pre-cut tape.
- **Sample depth:** 5 days per coin, not 20. R509's journal costs at $2,500 (`book_fills.csv`) are reserved, not read.
