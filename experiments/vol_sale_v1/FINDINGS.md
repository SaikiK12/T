# R592 `vol_sale_v1`: a week's insurance was sold too dear on XRP, not clearly on Solana; the last half-year gave nothing

**Answer by the frozen rule: PAYS.** Read once, 2026-12-24 ([protocol](PREREG.md), [output](results/read.txt)). One straddle at the money sold every Friday on SOL and on XRP, half each, hedged every hour at the cost measured on a venue without fees, 94 weeks from
December 2024 to September 2026: **+57.4 bp of the coins a week after costs (t 2.97, error 19.3).** No stake: see "What weakens it".

| For 2,000 € of coins sold (half SOL, half XRP) | bp a day | € a day | weeks above zero | worst week | best week |
|---|---|---|---|---|---|
| **after costs, all 94 weeks** | **+8.2** (t 2.97) | **+1.64** | 64% | −118 € | +114 € |
| costs doubled | +4.8 (t 1.74) | +0.96 | 60% | −122 € | +110 € |
| last 25 weeks, from April 2026 | +0.1 (t 0.02) | +0.02 | | | |
| the four coins, BTC and ETH added (seen before) | +4.9 (t 2.47) | +0.98 | 60% | −94 € | +84 € |
| cash | 1.2 | 0.24 | | | |

January to April 2025 makes 24% of the total, the first quarter of 2026 26%. 22 months: 73% above zero, worst −597 bp (June 2026), best +815, the best month is 15% of the total, skew of months −0.2; largest fall 725 bp. The money needed to hold the positions (margin on two venues) is not in these figures: they are per euro of coin, not per euro of capital.

## The parts
| After costs, bp a week | mean | t | 2024 (4 weeks) | 2025 | 2026 |
|---|---|---|---|---|---|
| XRP (93 weeks) | +101.0 | 4.05 | +233 | +126 | +52 |
| SOL (94) | +14.2 | 0.64 | +152 | −2 | +22 |
| BNB (33, to July 2025) | +30.5 | 1.16 | | | |
| TRX (31, 2026) | +30.0 | 1.28 | | | |
| AVAX (20, 2026) | −116.7 | −2.53 | | | |
| HYPE (13, from June 2026) | +15.4 | 0.38 | | | |
| BTC and ETH, same weeks, read before | +11.6 | 0.92 | +9 | +7 | +19 |

**XRP makes 88% of the gain.** Without it, SOL alone is not told from zero. Without the 5 best weeks the pair makes +32.2; without the 5 worst, +81.8.

## The dynamic line, promised to the owner: it takes away
Sold only when dear by Corsi's formula (next week's volatility from the last day, week and month): +29.3 a week (t 2.62), so **−28.1 a week against selling always (t −1.71)**. It held a quarter of the weeks on XRP and 4% on SOL. The formula expects too much volatility on these coins, and the option's price
already knows more than it does. It does fall less (worst week −302, skew +2.5).

## Is it an error? What was checked after the read ([output](results/after_read.txt))
- **A second program, written from the page alone** by a reader who had not seen the first: +57.35 for +57.36, the same strikes in all 187 cases, no fault found.
- **Fair prices give nothing:** on 40,000 made-up weeks that move exactly as sold, −0.03 bp (error 0.28).
- **Prices real sellers got** between 08:00 and 12:00, not Deribit's mark, sold at 12:00: in the second program XRP makes +101.6 after costs on the 80 weeks that had such a sale (+84 by the mark on the same weeks) and SOL +14.5; the pair +62.2 (t 3.08), not like for like with +57.4, since XRP is missing on 13 good weeks.
- **Slower hedges** keep it: before costs, XRP +126 hedged every hour, +133 on prices an hour old, +145 once a day; SOL +36, +30, +29.
- **One account instead of two** (hedge on Deribit's own perpetual at 5 bp a side, funding left out, rhythms tried after the read, [output](results/hedge_rhythm.txt)): hedged once a day the pair makes +50.1 at the middle of the 24 possible hours, but from +8.8 to +68.3 by the hour, and my first figure (+56.9, at the hour of the sale) was one draw. Remade only when it is off by 0.10 coin: the pair +47.4 (t 2.18), XRP +91.8, SOL +3.0,
  and the four coins +20.4 (t 1.24) against +35.7 at the cost of a venue without fees. XRP's gain does not need that venue; the four coins' does.
- The critic before the freeze had found one real fault (the strike was judged on each trade's own price, not on the last one of the hour), repaired before the read.

## What weakens it
1. **Nothing lately, not told from noise.** XRP by half-year from January 2025: +165, +86, +88, −24 (12 weeks). The pair since April 2026: +0.8 a week, 77 less than before (error 43; I chose the cut after the read). A straight line through the 94 weeks loses 51 bp a year (error 39). R411 saw bitcoin's premium shrink too.
2. **One coin.** The same rule lost heavily on AVAX (20 weeks). "Small coins' insurance is too dear" is not shown; "XRP's was, in 2025" is.
3. **The window had no disaster.** With the volatility sold assumed equal to the forecast, the same sale would have lost 1,928 bp on SOL in the week of 4 November 2022 (−386 € for 2,000 €) and 1,227 on XRP in that of 2 August 2024 ([output](results/tail.txt)): 2.3 and 1.8 times the worst week of the same coin here. Hours of 22 to 23% happened then, 15% at most in the bad weeks here; XRP rose by 107% inside one week of July 2023.
4. **On XRP the market was thin:** the middle Friday morning saw about 38,000 dollars of coin sold near the money, and 13 weeks had no such sale; those 13 earn 206 by the mark against 84 for the others (error of the gap about 67) and make 28% of XRP's gain.
5. **The two coins move together** (weekly gains correlate 0.49): this is less than two bets. Splits by coin and by date were made after the read; the frozen test is one.
6. **Two venues.** The option sits on Deribit and its hedge on Lighter: a jump inside the hour makes one side lose cash while the gain sits on the other. Margin, liquidation, and Lighter's own funding were not tested. The smallest order is 10 SOL (about 1,180 dollars) or 1,000 XRP (about 1,490).
7. Average volatility sold 73.8, realised 72.2: on SOL the averages are equal (72.5 and 73.0) and on XRP 4 points apart, about a third of its gain. The rest comes from the usual week, calmer than sold: a violent one costs a hedged seller less than its volatility says.

## What follows, by the page
The odds are 1,430 to 1 that the insurance was as dear as on BTC and ETH rather than fairly priced, on a bell curve that rare losses do not obey: the premium was there for the pair, mostly on XRP. Whether it still is, is another question, and the last half-year says "not seen". So: a paper lane on the four
coins, with a bought far option that caps the loss, frozen before its first Friday; no money before its date.

**What could still make this wrong:** the hedge's prices are Binance's hourly closes; the settlement uses the perpetual at 08:00, not Deribit's half-hour average; these weeks are not independent of BTC's and ETH's, which I knew to be mildly good.
