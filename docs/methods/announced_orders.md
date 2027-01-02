# Dossier: large orders announced in slices (TWAP on Hyperliquid)

**Closed the night it was opened, 31 December 2026: it paid for a year and pays no more** (R1445 and R1446, both GONE). Started 31 December 2026 (M517, M665, M666). The lead came from traders' own accounts, not from papers: their words were ヒゲ取り, 追従 (to follow), TWAP注文; the lab had filed it as "blocked for data" since November.

## 1. Sources read
- **Davide Barone, Fabrizio Lillo,** "Trading in the Sunshine or in the Shade", [arXiv 2606.15715v2](https://arxiv.org/pdf/2606.15715), in full. 465,000 announced orders on 199 contracts, 28 July 2025 to 23 March 2026. First slice 1 to 2 seconds after the record, then every 30 seconds; 51% finish, 34% are cancelled, 15% stop for lack of margin. Orders of 23 minutes or more taking over 12% of the volume: 20.7 bp at the end, 15.6 kept. Orders start with the trend. Little front-running seen. **No test of a rule after cost, none on later data.**
- **おーい磯野,** [note.com](https://note.com/_aaakk_/n/n3b2223a02246), by hand then by robot on Hyperliquid's spot market: follows large announced orders, leaves out accounts that often cancel, prefers short and big ones; hunted several times for tens of thousands of dollars.
- **Venue's rule:** [order types](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/order-types.md): a slice every 30 seconds at least, 5 minutes to 7 days, 3% of slippage at most, trigger and limit prices since 2 August 2026.

## 2. What the curve looks like (learning days, October 2025 to June 2026)
- **Before:** the price has already moved some 55 bp the order's way in the thirty minutes before it. The order does not start the move; the gain is the same whether that earlier move was small or large.
- **During:** the price climbs for as long as the order runs, faster at the start (a square-root shape): 15 minutes +15 bp, 30 minutes +25, one hour +30 to 37, longer ones +60.
- **After:** it comes back, within one to four hours for the short ones. An order that ran its whole length gives back 16 bp in the next hour; a cancelled one gives back nothing.
- **A formula that draws it** (Almgren and others' square root, then a decay): move(t) = Y·s·√(q·t) while the order runs, with s the coin's move a minute and q the order's share of the volume; after its end, that move fades. Not fitted yet.
- **What the people in it feel:** the one who announces is in a hurry after a move that has begun; those who follow leave together at the end, which makes the way back.

## 3. Rungs
1. **Follow, in one minute after the start, out one minute after the end:** read twice, GONE twice. All coins, July to September 2026: −18 dollars a day on 2,000 (+3.6 without two lines lost whole), after +28 on the days that chose it ([R1445](../../experiments/announced_v1/FINDINGS.md)). The four large coins, October to December 2026: −1.1, after +13.6, +8.0, +4.3 and +4.1 a day in the four quarters before, replayed at Binance's prices ([R1446](../../experiments/announced_big/FINDINGS.md)).
2. **The other side at the end** of an order that ran its whole length and moved the price by 30 bp, for 55 minutes. Learning days only: +6.5 a day (t 2.6), two thirds of it in ten days ([output](../../experiments/announced_v1/results/flip.txt)); on the four large coins alone t 1.6. Too irregular for three months to tell, and on small coins Lighter's price would take most of it. Not tested; the hour after the end of the orders of July to December 2026 is unopened.
3. **The first seconds:** +9 bp in the first minute on the learning days, half of it before the tenth second. It needs a program always awake, against others who already have one. Not tested.
- **The recorder** of the public list, started that night, was stopped and taken out of the tree (commit `eb78d40c7` holds it): nothing waits for it.

## 4. Traps
- Unrolled orders of the same account are many: count days and accounts, not lines.
- An order's average executed price is in the venue's answer: never read it for a window still closed.
- Announcing, letting followers push, then cancelling and selling to them costs the one who announces nothing but the slices done.
- **A year of life.** The four large coins' gain fell by two thirds in three quarters, stood still for one, then was gone: a public list, a small sum each time, no door to keep others out. That followers took it is likely, not shown.
