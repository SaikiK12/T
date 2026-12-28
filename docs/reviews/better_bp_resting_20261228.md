# Better basis points on the waiting-order book (2026-12-28)

The owner asked to keep looking for better BP, methods, strategies or dynamic strategies. Cash is 1.21 bp a day, 0.24 € on 2,000 € ([yields](yields_20261203.md)). Stake stays cash, leverage 1. No order. Hyperliquid `mkts:BVIV` is delisted and is not used.

The strongest measured book is R1422: waiting 200 bp from the fair price while New York is shut, **+168.8 bp of capital a week-end, 4.16 € a day on 2,000 €** on 26 week-ends the rule had not seen ([FINDINGS](../../experiments/resting_weekend_v1/FINDINGS.md)). The Sunday share fade on the same week-ends made 0.68 €. R1425 is the forward page, unread until June 2027. Week-ends from 13 November 2026 stay shut for prices (R1416).

## Choice
| Lead | If true, €/day on 2,000 € | P | Why this one |
|---|---|---|---|
| Charge R1422 at the fee and book a waiting order pays | 4.16 now; a cheaper fill raises it | measured | R1422 charged 7.85 bp, R530's taker figure, and wrote that a waiting entry should cost less |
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
| maker in, taker out, a fill | **4.25** |
| taker both sides, a fill | 7.90 |
| R1422 charged | 7.85 |
| from 11 December, maker in taker out | 3.38 |
| Monday 04:00 UTC exit, half-spread | 2.08 |

The mean maker-taker cost is 9.08 bp: a few thin names pull it. The median is the figure R530 used for 7.85.

## Recost of R1422
Public 4-hour candles fetched again through 9 November 2026. The frozen read is reproduced: 319 fills, **+168.8 bp, t 3.63, 4.16 € a day** ([output](better_bp_resting_20261228/recost.txt)).

At 4.25 bp a fill: **+173.7 bp, t 3.70, 4.28 € a day**. The cheaper cost adds 4.9 bp of capital a week-end, 0.12 € a day. At twice 4.25 bp the account is +167.9 bp, still PAYS.

Cost is not the wall of this book. The wall is still the queue: no order of ours has waited there.

## Same rule on the 14 other markets
[The non-stock read](../../experiments/resting_ns_v1/FINDINGS.md): **UNDECIDED**, +12.5 bp a week-end (t 0.76), 0.31 € a day, 0.12 € without the best week-end. EUR, GBP, JPY, SP500 and XYZ100 never filled at 200 bp. CL and BRENTOIL lose. Not a second book.

## What stays open
- R1425, one look from 8 June 2027. Fill and queue still unproven.
- R1416, Sunday fade from 11 December, looks in 2027. Prices of those week-ends stay shut.
- Carry R509, about 17 February 2027.
- R596's Hyperliquid BVIV cost look stops unless the contract reopens. Bitfinex R597 is unchanged.
- A dynamic filter on the waiting order (skip Sunday 20:00-24:00, cap the net) was seen after R1422's read. It waits for week-ends the rule has not used.

No stake.
