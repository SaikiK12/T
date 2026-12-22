# Pooled structural carry: why breadth does not help, and what the design gap really is (2026-12-22)

**Short answer.** Two units (FUNDMATH, POWER) proposed one pooled forward lane over every "structural" funding pair,
meaning long a venue without an interest term and short a venue with the 0.01%/8h floor. The history refutes the
idea.
- **Only pairs with Kraken as the long leg pay after costs.** Every other no-interest long (Deribit, Bitfinex, dYdX)
  loses money once costs are paid.
- **Pooling dilutes the edge.** Wider books earn less than Kraken + Hyperliquid alone, and the all-venue book is
  below cash.
- **No lane was frozen**, so R603 is unused. The "design gap" family is, in effect, one bet: Kraken's perpetual
  funding pays longs. R509/R510 already test it forward on the pair the owner can trade.

## Data and rule

- **Script:** `scripts/a_carrypool_power.py` (tests: `tests/test_a_carrypool_power.py`). Outputs are in
  `experiments/a_carrypool_fwd/power/` (panel costs) and `power_optimistic/` (no taker fee).
- **Panel:** `data/allvenue_funding` (provenance `docs/provenance/allvenue_funding.json`), cut before 2026-10-22
  00:00 UTC. That cut is FUNDMATH's, and the first forward carry day. No forward window of R509, R510, R512, R520,
  R524 or R527 is read. A rerun reproduces the committed `summary.json` exactly.
- **Rule:** R275's rule as `lab/xfund_v3.py` implements it (the v3 version fixes the reused-ticker bug): 14-day
  lookback, 5% threshold, 20 slots, the correlation guard, a stale exit after 3 untraded days, and a 20% blowout exit.
  Each pair book is run separately, and pooled books take equal capital per pair.
- **Costs per leg-side at 1x:**
  - Kraken 18 + 5 bp fee, and Hyperliquid 7.6 + 4.5 bp fee: these are R510's measured walks
    (`experiments/xfund_eea_fast/FINDINGS.md`) plus the taker fee;
  - other venues: twice the median book walk (`data/allvenue_books`) plus the fee. Binance's books are blocked from
    this host, so it uses Hyperliquid's walk.
  - The optimistic case drops the taker fee on Kraken and Hyperliquid. It moves the means by about 0.1-0.3 bp/day,
    and no conclusion changes.
- **Window:** Kraken's perpetual funding history starts on 2025-12-17. Kraken pairs are therefore read only over
  2026-01-01..10-21 (295 days, one regime). The other pairs run from 2024-01-23.

## Pair by pair (bp/day of pair capital; cash is 1.13, the stake's bar 1.52)

| Long > short | Days | Funding | Net 1x | 2x | 3x | NW t (1x) |
|---|---|---|---|---|---|---|
| Kraken > Binance | 295 | 9.27 | **7.15** | 5.92 | 4.69 | 6.41 |
| Kraken > Gate | 295 | 9.70 | 6.25 | 4.07 | 1.89 | 6.67 |
| Kraken > MEXC | 295 | 7.60 | 5.78 | 4.66 | 3.55 | 6.12 |
| **Kraken > Hyperliquid** (EEA) | 295 | 7.03 | **5.54** | 4.35 | 3.15 | 7.11 |
| Kraken > OKX | 295 | 6.91 | 4.83 | 3.32 | 1.82 | 6.12 |
| Kraken > KuCoin | 295 | 8.23 | 4.29 | 1.07 | -2.14 | 4.95 |
| Kraken > Lighter (EEA) | 295 | 3.31 | 1.89 | 0.90 | -0.08 | 4.43 |
| dYdX > Hyperliquid (EEA) | 1004 | 2.72 | 1.17 | -0.32 | -1.81 | 1.40 |
| Deribit > Binance | 1004 | 1.52 | 0.88 | 0.32 | -0.25 | 3.49 |
| Deribit > Hyperliquid (EEA) | 1004 | 1.45 | 0.74 | 0.17 | -0.40 | 3.99 |
| Bitfinex > Hyperliquid | 638 | 0.67 | 0.39 | 0.18 | -0.03 | 2.17 |

`pairs.csv` lists all 36 pairs. Every pair with Deribit, Bitfinex or dYdX as the long leg is below cash at 1x. In
2026, those longs collected 1.48 bp/day of funding and netted -0.69 bp/day over 6,285 pair-days.

## Pooling

| Book | Pairs | Window | Net 1x | 2x | 3x | Excess over cash, 1x | Effective pairs | Days to 80% power vs cash |
|---|---|---|---|---|---|---|---|---|
| Kraken > HL alone | 1 | 2026 | 5.54 | 4.35 | 3.15 | **4.41** | 1 | about 119 |
| EEA, forward-tradable | 4 | 2026 | 2.19 | 1.37 | 0.56 | 1.06 | 3.05 | about 239 |
| EEA, forward-tradable | 4 | 2024-01..2026-10 | 1.16 | 0.56 | -0.04 | 0.03 | 3.05 | never in 4 years |
| EEA, all six pairs | 6 | 2026 | 1.13 | -0.07 | -1.28 | 0.00 | 4.0 | never |
| All venues | 28 | 2026 | 0.69 | -0.74 | -2.18 | -0.44 | 5.9 | never |

- **Diversification is real.** The mean daily correlation between pair nets is about 0.10 (EEA) and 0.17 (all
  venues), so the pooled variance falls.
- **The mean falls faster.** Adding a pair without Kraken adds a near-zero or negative mean and costs.
- **The Kraken-long pairs are not independent of each other.** Their daily nets correlate 0.43 on average (0.04 to
  0.74), and their funding 0.52. Pooling them would add little information beyond Kraken + Hyperliquid.

**The disagreement between the two units is settled.** FUNDMATH's "660-934 days" holds for a structural pooled book
(here 603-920 days at a 0.67 bp/day excess). POWER's "mid-2027" holds only for books dominated by Kraken + HL.

## What the "design gap" is

FUNDMATH showed what the formula guarantees: at zero premium, a no-interest long against a floor short earns 3 bp/day.
The data show that this structural part is not what pays:
- Deribit, Bitfinex and dYdX have the same structure and lose after costs.
- Kraken longs collected 7-10 bp/day in 2026 because Kraken's perpetuals traded at a discount, so Kraken shorts paid
  longs. FUNDMATH puts only 14% of Kraken > HL's selected return down to structure.

**Inference, unverified:** Kraken is the main regulated EEA derivatives venue, and spot holders who hedge there by
shorting would push its perps to a discount. If so, the edge is a hedging-demand premium that Kraken shorts pay. It
lasts as long as that demand exceeds the arbitrage capital willing to be long on Kraken.

**It is shrinking.** Kraken > HL by month, net at 1x:

| Month | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct (to 21st) |
|---|---|---|---|---|---|---|---|---|---|---|
| Funding | 12.8 | 8.5 | 9.6 | 4.2 | 8.8 | 6.8 | 4.7 | 5.0 | 5.1 | 4.1 |
| Net | 12.1 | 5.3 | 10.1 | 1.8 | 6.4 | 5.0 | 3.0 | 4.0 | 3.5 | 3.4 |

R510's forward look 1 (2026-11-20..12-19, net 3.97 bp/day) fits the level of the last four months. Its own last
four days were lower (2.1, 2.6, -1.7, 1.3).

## Recommendation

1. **Do not register a pooled structural lane.** The history says it would be a monitor that cannot beat cash within
   a year (R603 stays unused).
2. **R509/R510 are the right tests.**
   - Their next looks decide the money question on the one pair that pays and that the owner can trade
     (`docs/reviews/pending_power_20261222.md`: R509 look 1 is about 2027-02-17).
   - The 180-day look is the real test, because look 1 mostly re-reads days already seen.
3. **Watch the decay rather than the mean.** A frozen read cannot be changed. Before the next look, the owner can
   decide (outside the frozen rule) that two consecutive months below cash (1.13 bp/day) stop the stake, whatever the
   pooled t says.
4. **Before any stake, the owner checks two account facts** (FUNDMATH §4):
   - **Kraken EEA derivatives access.** Is the account allowed perps, and at what leverage? ESMA CFD rules may cap
     retail at 2:1 (L001).
   - **Collateral yield.** Do Kraken Earn balances and USDC on Hyperliquid keep earning while posted as margin? If
     they do, about +1.5 bp/day goes on top of the carry, which roughly doubles the excess over cash.
5. **Cheaper legs help, but less than the first draft of this page said.**
   - Under the R275 rule, Kraken > HL pays about 1.2 bp/day per 1x of costs (5.54 at 1x, 3.15 at 3x). R510's forward
     costs were 1.06 bp/day over its first 30 days, most of it on day 1 (opening the book).
   - Cutting costs by a third is worth about 0.4 bp/day, about a tenth of the net.
   - **Correction (2026-12-22):** the Kraken passive-entry study exists. R513 `passive_kraken_v1` measured a resting
     order with a 6 h taker fallback on Kraken's thin perps at +4.91 bp per leg-side (NW t 3.03, gate 0 PASS), and R514
     `passive_kraken_fwd` measures it forward on R509's and R512's legs. What is missing is the same measure on the
     Hyperliquid legs.

## What was not checked
- Kraken has only 10 months of history, all in one regime. There is no out-of-sample year for Kraken pairs.
- The costs are one evening's book snapshots plus R510's measured walks. Binance's cost is a proxy.
- The hedging-demand explanation is an inference. No positioning data was read.
- Power figures use `lab/anytime_v2.py`'s monitor on simulated paths at the history's long-run sd (400 paths per
  point).
