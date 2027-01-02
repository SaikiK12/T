# Better basis points on the waiting-order book (2026-12-28)

The owner asked to keep looking for better BP, methods, strategies or dynamic strategies. Cash is 1.21 bp a day, 0.24 € on 2,000 € ([yields](yields_20261203.md)). Stake stays cash. No order. Hyperliquid `mkts:BVIV` is delisted and is not used.

The resting lanes put 15% of capital per fill, on at most the first 19 fills (up to 2.85x capital gross); 5x is the suggested margin setting. Every EUR/day figure below is **not leverage 1**.

The strongest measured book is R1422: waiting 200 bp from the fair price while New York is shut, **+168.8 bp of capital a week-end, 4.16 € a day on 2,000 € (not leverage 1)** on 26 week-ends the rule had not seen ([FINDINGS](../../experiments/resting_weekend_v1/FINDINGS.md)). The Sunday share fade on the same week-ends made 0.68 €. R1425 is the forward page, unread until June 2027. Week-ends from 13 November 2026 stay shut for prices (R1416).

## Choice
| Lead | If true, €/day on 2,000 € | P | Why this one |
|---|---|---|---|
| Charge R1422 at the fee and book a waiting order pays | 4.16 now (not leverage 1); a cheaper fill raises it | measured | R1422 charged 7.85 bp, R530's taker figure, and wrote that a waiting entry should cost less |
| Same waiting order on the 14 non-stock markets | unknown; R464's Sunday fade was NULL | 0.12 | widen the breakthrough before leaving it |
| Carry Kraken + Hyperliquid, thinner coins | under cash on coins above $1M of Kraken volume | already read 27 Dec | closed as a way to more BP |
| Orderly BVIV after the Hyperliquid delist | assumed, 0 volume on 27 Dec | low | one snapshot, not a net |
| Leverage on the carry | multiplies a small net | arithmetic | does not create BP |

The two retained leads are the cost of the waiting order, and the same rule on the other trade.xyz week-end markets.

## Cost of a waiting fill
Fee page read 2026-12-28: [trade.xyz fees](https://docs.trade.xyz/perpetuals/mechanics/fees). Growth-mode tier 0: maker 0.30 bp, taker 0.90 bp. Standard HIP-3: maker 3.00, taker 9.00. Of R462's 76 names, four pay the standard fee: MSTR, PURRDAT, STRC, BMNR (`markets/2026-12-28.csv`).

Books: cost columns only, week-ends of 14 November to 26 December 2026 ([output](better_bp_resting_20261228/cost.txt)).

| | median bp |
|---|---|
| half-spread of 1,000 dollars, before 11 December | 2.84 |
| maker in, taker out, a fill, pooled over names and hours | **4.25** |
| taker both sides, a fill | 7.90 |
| R1422 charged | 7.85 |
| from 11 December, maker in taker out | 3.38 |
| Monday 04:00 UTC exit, half-spread | 2.08 |

The pooled median is 4.25 bp. The mean maker-taker cost over those hours is 9.08 bp: a few thin names pull it. R1422's fills land on those thinner names, so the pooled median is not the account's cost.

## Recost of R1422
Public 4-hour candles fetched again through 9 November 2026. The frozen read is reproduced: 319 fills, **+168.8 bp, t 3.63, 4.16 € a day (not leverage 1)** ([output](better_bp_resting_20261228/recost.txt)).

Charging each of those 319 fills with its own contract's recorded cost ([own cost](../../experiments/resting_weekend_v1/results/own_cost.txt)): **+168.0 bp, 4.14 € a day (not leverage 1)** at each contract's own median (mean fill cost 7.8 bp), and **+165.2 bp, 4.07 € a day (not leverage 1)** at each contract's own third quartile (mean fill cost 9.7 bp). The cheaper pooled median does not raise the book: 4.14 and 4.07 sit beside the frozen 4.16. A first recost that applied 4.25 bp to every fill printed 4.28 € (not leverage 1); that figure used the pooled median, not the contracts R1422 actually filled.

Cost is not the wall of this book. The wall is still the queue: no order of ours has waited there.

## Same rule on the 14 other markets
[The non-stock read](../../experiments/resting_ns_v1/FINDINGS.md), registered as R1428 (the page was frozen as R1426 before that id was taken by the Asian nights): **UNDECIDED**, +12.5 bp a week-end (t 0.76), 0.31 € a day (not leverage 1), 0.12 € without the best week-end (not leverage 1). EUR, GBP, JPY, SP500 and XYZ100 never filled at 200 bp. CL and BRENTOIL lose. Not a second book.

A later page asked a different distance on a subset of those markets: [R1452](../../experiments/resting_futures_v1/FINDINGS.md) waited 1% on indices, metals and currencies while Chicago was shut, and said PAYS narrowly on twenty unread winter week-ends (1.18 € a day, 0.38 without the three best; both not leverage 1). That read does not rewrite R1428.

## What stays open
- R1425, one look from 8 June 2027. Fill and queue still unproven.
- R1453, the 1% orders on indices, metals and currencies, one look from 8 June 2027.
- R1416, Sunday fade from 11 December, looks in 2027. Prices of those week-ends stay shut.
- Carry R509, about 17 February 2027.
- R596's Hyperliquid BVIV cost look stops unless the contract reopens. Bitfinex R597 is unchanged.
- A dynamic filter on the waiting order (skip Sunday 20:00-24:00, cap the net) was seen after R1422's read. It waits for week-ends the rule has not used.

No stake.
