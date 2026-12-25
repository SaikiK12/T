# FINDINGS: kraken_samsung_v1 (R1409)

**Verdict: UNDECIDED.** Selling Samsung's contract on Kraken and buying it on trade.xyz made +3.12 bp of the capital a day from 1 October to 10 November 2026, after costs and closing (0.62 € a day on 2,000 €, cash 0.24 €); above cash by 1.91 bp, t 0.55 on six blocks. The payment that was worth 34 bp of one leg a day in September was worth 12.5 in October and −1.7 in November. It is a new contract's excess, and it was closing.

**Yield, never-opened days:** +3.12 bp a day, 0.62 € on 2,000 € (1,000 € in each leg); days above zero 54%, skew +0.1, worst day −34 bp (−6.8 €), worst week −61 bp (−12 €). At twice the costs +3.46 (the rule then skips the trade that lost).

Run: `python scripts/run_kraken_samsung.py fetch`, then `read`, 2026-12-25 07:13 UTC, once, after the freeze (page sha `cd046747…`) pushed in `f93716a10`. Output: [`results/read.txt`](results/read.txt); description after the read: [`results/after.txt`](results/after.txt).

## Numbers
| | September (opened before) | October | November, to the 10th |
|---|---|---|---|
| Kraken's buyers paid, bp of one leg a day | 30.2 | 11.9 | −1.5 |
| trade.xyz's buyers paid | −3.9 | −0.5 | +0.2 |
| Gap | +34 | +12.5 | −1.7 |
| Kraken's volume a day, middle | 37 k$ | 295 k$ | 309 k$ |

| Trade | Payments | Prices | Costs, bp of one leg |
|---|---|---|---|
| 1 to 31 October, Kraken sold | +363 | +11 | −45 |
| 1 to 7 November, Kraken bought | −19 | −9 | −45 |

- **Prices cost nothing:** +0.03 bp a day. The two contracts stay within 24 bp of each other (spread), 1 bp apart in the middle.
- **Kraken's side makes the gap;** trade.xyz's payment is about zero. No hour near the 50 bp cap this time.
- **Without any rule** (Kraken sold for the 41 days): +3.76 bp a day. The rule is worse by 0.64: its second trade, the other way round, lost 73 bp of one leg.

## What it says
- The gap fell while the volume rose eight times: more hands on the contract, less left for each. Same story as R570 on young coins (the gap of a new contract closes), except that here October repaid its costs eight times.
- **R547 had missed this pair** because the two platforms name the share differently. Any comparison across platforms starts from the thing, not from the ticker.
- **KXSTOCK1 is closed for a French resident on Kraken alone:** tokenised shares cost 0% (resting) or 0.08% in the order book, but clients of the European Economic Area only have "Convert", at 1% ([availability](https://support.kraken.com/articles/xstocks-availability), updated 11 November; [fees](https://www.kraken.com/pro/fees), both read 2026-12-25). The contracts on shares are open to them ([list](https://support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea), updated 18 December).

## What could make it false (critic with a second program, same day: every figure above confirmed)
1. **Six blocks only,** and prices moving by 24 bp make most of the noise.
2. **Costs:** one holiday's book (16 bp a side for 1,000 dollars); conversion of euros left out.
3. **Fills** at the last price of the hour, on a contract with a wide spread.

## Next
The page announced a second look on 19 November to 24 December. **It is not run as written:** it would open nights that R469 keeps closed until February and payments of trade.xyz kept until 20 January. Decided before any row after 10 November was opened. Instead, the same rule goes forward on every share that has a contract on both platforms, Samsung among them (KGAP1 in the [register](../../docs/reviews/open_questions.md)). No money. No order.
