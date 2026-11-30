# FINDINGS: mechanism_placebo_v1 (R533). The funding floor cannot be told apart from venue identity: NULL

**Verdict: NULL** by the frozen rule. Run once on 2026-11-30 after the PREREG (sha 084647c2…) was frozen and pushed in
commit 092ba4cf. Results: `results/report.json`. Trials: 1 decided. Attribution on seen data; no money rides on it.

- **Reproduction:** R525's twelve full-window annual nets match its report within 0.01 point. The run stops
  before writing otherwise (`scripts/run_mechanism_placebo.py`, `reproduction_gaps`), and the table below shows
  the same values as R525's report. Environment: the pinned pandas 2.2.3 stack.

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

## What it means (rewritten after the room's critic, `docs/reviews/room_20261130/critic_r533.md`; checked by me)
- **The floor contrast has the predicted size, but the placebo cannot attribute it.**
  - C = +8.57 falls inside the design-gap range the PREREG wrote (+5 to +15), not near 0.
  - But three labelings beat it, and all of them combine Bitfinex with two floored venues: {bitfinex, binance,
    gate} 12.51, {bitfinex, gate, hyperliquid} 10.81, {bitfinex, binance, hyperliquid} 9.22 (recomputed by me from
    the report).
  - With seven venues, venue-specific levels (Kraken's gains, Bitfinex's recent losses) are as large as the effect
    being tested. The floor is neither confirmed nor refuted. "Dispersion" was the PREREG's alternative, and this
    test did not establish it either.
- **The contrast is Kraken's** (arithmetic on the table, common window; checked by the critic and by me):
  - Kraken: floor pairs +29.2% against same-design pairs −0.7%, a contrast of +29.9;
  - Bitfinex: −4.7% against −1.3%, so −3.4;
  - Deribit: +2.7% against +3.5%, so −0.8.

  On Bitfinex and Deribit, mixing designs adds nothing.
- **Two floor × floor pairs pay at Kraken's level on these ten months:** gate+kucoin +32.40% and binance+kucoin
  +22.52%. The other four floor × floor pairs earn +5.3% to +9.8%, and KuCoin's pairs with Bitfinex and Deribit do
  not pay (−1.70, +2.32). So no simple "thin venue" rule explains the table either. The funding behind it is not
  in this report.
- **Bitfinex's floor pairings have negative point estimates over the last ten months** (−1.7% to −6.7%), while
  their full windows are positive. R524 (Bitfinex + Binance forward) and the Bitfinex leg of R527 start from there.
  This is a description of seen data, not a test.
- **Costs are flattering here.** The book charges 7 bp a leg. KuCoin's measured cost is 26-30 bp a side even at $1k,
  and 79-104 bp at $5k (`book_costs_v1/FINDINGS.md:52-53`). Kraken's thin books cost about 15-20 bp
  (`xfund_eea_v1/FINDINGS.md:85`). The KuCoin and Kraken levels above are upper bounds. Q3 in
  `registry/refresh_queue.csv` re-costs them.
- **What changes:**
  - the cards and the owner's map no longer say the floor is the proven mechanism (`gap_breadth_v1/FINDINGS.md:47`
    said "The faille is a property of venue design, not of a pair"). It is a candidate that this test could not
    separate from Kraken;
  - widening should test Kraken-like venues and real costs, not "any floorless venue".
- **What does not change:**
  - the December mapping (it reads forward funding on fixed books);
  - the forecasts already written. This round's own forecast (P(PASS) 0.28) resolved 0 in F052.

## What could invalidate this
- **Ten months, seen data.** The common window is short, and every pair here was read before in some form.
- **Thirty-five labelings are coarse.** Rank 4 is not far from rank 2. A larger venue set would sharpen the
  placebo.
- **Costs are 7 bp a leg,** below every measured KuCoin band (26-30 bp at $1k). See above.
- **Few same-design pairs per venue:** two for each floorless venue. Kraken+Deribit traded 143 times.

## Corrections after the room's critic (`docs/reviews/room_20261130/critic_r533.md`)
- My first version read the NULL as "the edge is dispersion". The critic showed that C sits in the design-gap range,
  and that dispersion was never tested. Rewritten: the test cannot attribute.
- "Venues without a design gap pay at Kraken's level" rested on 2 of 6 floor × floor pairs; corrected.
- "The paying pairs share a venue whose alt coins carry extreme funding" was an inference with no funding data in
  the report; withdrawn.
- The cost caveat understated KuCoin's costs (26-30 bp even at $1k); corrected.
- The R525 quote is now complete.
- Direction: the main errors pushed toward the new story, again (L064).


## Addendum, 2026-11-30 night (self-review 5): evidence the design did not use
- **The lab had a time-series decomposition five days before this round** (`docs/reviews/reflection_20261125_decay.md`
  §4, R508's seen Kraken + Hyperliquid window; the book traded from 2025-12-08). In January-March 2026 the
  design-signed gap (long Kraken, short Hyperliquid) was negative on average (−22.1, −10.4, −11.1%/yr), while the
  book earned 4.51, 2.80 and 2.41% a month: it earned from the reverse side. In December (+2.9) and April-July
  (+5.8 to +17.9) the gap was in the design direction. The monthly return tracked
  the top-20 |gap| at 0.91.
- **What it adds to this NULL, and what it does not.** On one pair, the profit followed realized dispersion in either
  sign, so on that pair the floor's direction was not the source of the winter profit. It does not attribute the
  cross-section, and it is not a test (seen data, descriptive). This round's verdict stands: across venues, the
  floor cannot be told apart from Kraken.
- **Why it was missed:** the page is a reflection, not a round, and no index page linked it. Linked now from the
  approach map, card A1 and the family ledger; `scripts/seen_rounds.py --pages` finds such pages.
