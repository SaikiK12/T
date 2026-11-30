# FINDINGS: mechanism_placebo_v1 (R533). The funding floor is not what separates paying carry pairs: NULL

**Verdict: NULL** by the frozen rule. Run once on 2026-11-30 after the PREREG (sha 084647c2…) was frozen and pushed in
commit 092ba4cf. Results: `results/report.json`. Trials: 1 decided. Attribution on seen data; no money rides on it.

- **Reproduction:** R525's twelve full-window annual nets match its report within 0.01 point (the run's check
  passed), under the pinned pandas 2.2.3 stack.

## The decided test (common window 2025-12-01..2026-09-30, 304 days for every pair)
| Statistic | Value | Rule |
|---|---|---|
| Within-venue contrast C (mixed-design pairs minus same-design pairs, mean over Kraken, Bitfinex, Deribit) | **+8.57 points** | > 0: holds |
| Rank of the true labeling among the 35 ways to call 3 of 7 venues "floorless" | **4th** (p = 4/35 = 0.114) | ≤ 2/35: fails |
| Placebo C values above the true one | 12.51, 10.81, 9.22 | |

## By pair (annual %, 1x, 7 bp a leg)
| Pair | Kind | Full window | NW t | Common window | Trades |
|---|---|---|---|---|---|
| kraken+binance | floorless × floor | 32.43 | 7.34 | 32.43 | 212 |
| kraken+gate | floorless × floor | 31.43 | 7.59 | 31.43 | 210 |
| kraken+hyperliquid | floorless × floor | 21.96 | 7.05 | 21.96 | 206 |
| kraken+kucoin | floorless × floor | 30.99 | 9.45 | 30.99 | 212 |
| kraken+bitfinex | floorless × floorless | −5.48 | −3.10 | −5.48 | 345 |
| kraken+deribit | floorless × floorless | 4.15 | 5.53 | 4.15 | 143 |
| bitfinex+binance | floorless × floor | 3.54 | 2.95 | −5.53 | 977 |
| bitfinex+gate | floorless × floor | 4.33 | 5.11 | −6.67 | 831 |
| bitfinex+hyperliquid | floorless × floor | 5.28 | 4.02 | −5.02 | 500 |
| bitfinex+kucoin | floorless × floor | 6.70 | 7.27 | −1.70 | 992 |
| bitfinex+deribit | floorless × floorless | 6.22 | 6.44 | 2.84 | 604 |
| deribit+binance | floorless × floor | 6.80 | 6.53 | 2.53 | 665 |
| deribit+gate | floorless × floor | 7.02 | 6.53 | 2.49 | 684 |
| deribit+hyperliquid | floorless × floor | 4.43 | 6.69 | 3.58 | 519 |
| deribit+kucoin | floorless × floor | 6.04 | 6.33 | 2.32 | 752 |
| binance+gate | floor × floor | 13.12 | 3.40 | 6.13 | 1316 |
| binance+hyperliquid | floor × floor | 9.95 | 8.62 | 6.17 | 587 |
| binance+kucoin | floor × floor | 11.15 | 8.38 | 22.52 | 1175 |
| gate+hyperliquid | floor × floor | 12.09 | 8.05 | 5.26 | 590 |
| gate+kucoin | floor × floor | 15.34 | 9.79 | 32.40 | 1136 |
| hyperliquid+kucoin | floor × floor | 10.40 | 14.03 | 9.77 | 583 |

| Group, common window | Pairs | Mean annual 1x |
|---|---|---|
| floorless × floor | 12 | +9.07% |
| floor × floor | 6 | **+13.71%** |
| floorless × floorless | 3 | +0.50% |

## What it means
- **The contrast comes from Kraken alone** (arithmetic on the table, common window):
  - Kraken's floor pairs average +29.2% and its two same-design pairs −0.7%: a contrast of about +29.9 points;
  - Bitfinex's floor pairs average −4.7% and its same-design pairs −1.3%: about −3.4;
  - Deribit's floor pairs average +2.7% and its same-design pairs +3.5%: about −0.8.

  Kraken is special; the floor is not.
- **Venues without a design gap pay at Kraken's level.** gate+kucoin +32.40% and binance+kucoin +22.52% on the same
  ten months, both between two floored venues. What the paying pairs share is a venue whose alt coins carry extreme
  funding (Kraken, KuCoin), not a missing interest term.
- **The lab's story needs rewording.**
  - "The faille is a property of venue design" (`gap_breadth_v1/FINDINGS.md:47`) is not supported against its
    placebo.
  - The edge is cross-venue funding dispersion. It is largest where one leg sits on a venue with thin alt coins.
  - The floor may add something on Kraken, but this test cannot separate that from Kraken itself.
- **Bitfinex has lost money in every floor pairing over the last ten months** (−1.7% to −6.7%), while its full
  windows are positive. R524 (Bitfinex + Binance forward) and the Bitfinex leg of R527 start from that.
- **What it does not change:**
  - the December mapping (`docs/reviews/december_decision_20261125.md`): it reads forward funding on fixed books;
  - the forecasts.
- **What it does change:**
  - how the edge is described to the owner and on the cards;
  - what drives its decay: leverage demand on thin venues, not a formula;
  - where to widen next: other venues with thin, retail-heavy alt books, with any partner.

## What could invalidate this
- **Ten months, seen data.** The common window is short, and every pair here was read before in some form.
- **Thirty-five labelings are coarse.** Rank 4 is not far from rank 2. A larger venue set would sharpen the
  placebo.
- **Costs are 7 bp a leg.** KuCoin costs 79-104 bp a side at $5k (`book_costs_v1/FINDINGS.md:53`). The KuCoin pairs'
  lead may not survive real costs; Q3 in `registry/refresh_queue.csv` measures it.
- **Few same-design pairs per venue:** two for each floorless venue. Kraken+Deribit traded 143 times.
