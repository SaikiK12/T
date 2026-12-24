# Selling volatility: the sale of an option, its price hedged away, held to the end

**In plain words.** A buyer pays today for protection until a date. The seller hedges the price every hour and is left with one bet: that the market will move less than the price of the option supposes.

## 1. The formula, with units
- Gain of a hedged short option ≈ Σ over the hours of ½ × gamma × S² × (implied² × Δt − r²): the daily time value received against the squared move. One week's straddle at the money, in bp of the coin: **11.05 × (implied − realised volatility, in points)**.
- **Checked on R409's 591 weeks:** the gain moves by 6.7 bp a point on BTC (correlation 0.77) and 5.1 on ETH (0.70), not 11: moves far from the strike no longer count, and moves near it count more: the strike leaves about two fifths of the variance unexplained on BTC, half on ETH.
- The cost to beat: (sale under the mark + fees + hedge) / 11.05 = about 2 points of volatility a week at the cost of a venue without fees, 5 at ordinary fees.

## 2. The field
- **Peter Carr and Liuren Wu, 2009** ("Variance Risk Premiums", Review of Financial Studies) and **Gurdip Bakshi and Nikunj Kapadia, 2003** ("Delta-Hedged Gains and the Negative Market Volatility Risk Premium", same review): the two founding measures. From memory, not re-read here.
- **Caio Almeida, Maria Grith, Ratmir Miftachov and Zijin Wang, 2025** ([arXiv 2410.15195v2](https://arxiv.org/abs/2410.15195), read 2026-12-24): bitcoin options of 27 days on Deribit, July 2017 to December 2022. Their Table 2: implied variance 0.72, realised 0.58, premium 0.14 a year (2% for the S&P 500);
  implied over realised is 0.46/0.29 = 1.59 in calm markets and 0.86/0.74 = 1.16 in agitated ones. No cost, no trade.
  **Checked on our seen weeks:** not found at one week. After ranking each week's volatility against its last 52: BTC's gain is 8.5% of the option's price in calm weeks and 7.4% in agitated ones (errors 1.7 and 2.2); ETH's 5.1% and 8.1% (1.8 and 2.1), the other way.
- **Fulvio Corsi, 2009** (heterogeneous autoregression): next week's volatility from the last day, week and month. On our weeks it explains 0.37 of the variance of the log, the option's own price 0.48: the price already knows more than the formula.

## 3. Every test here
| Test | What | Answer |
|---|---|---|
| R209 | Deribit's index minus past volatility, to time the coin | NULL |
| R239, R241 | the same premium on the S&P 500; holding SVXY when the curve is in contango | measured, positive; NULL after costs, falls of 45 to 66% |
| R409 | one straddle a week, BTC and ETH, hedged hourly at 5 bp | +44.0 and +40.8 bp a week before costs, −12.2 and −18.0 after: NULL |
| R410 | resting orders and wider hedge bands | bands help (+15.6, t 1.30 on BTC); resting orders are picked off: NULL |
| R411 | 30-day index against what followed | +8.2 points BTC, shrinking: +0.7 in 2026 |
| R751, R755 | one-day options over announcements; Saturday sold, Sunday bought | NULL; PARTIAL, small, 2026 reversed |
| **R592** | R409's rule on SOL and XRP, hedge at the cost of a venue without fees; and only when dear by Corsi's formula | PAYS: +57.4 bp of the coins a week after costs (t 2.97, 94 weeks), XRP +101.0, SOL +14.2, nothing since April 2026; only when dear: −28.1 a week ([findings](../../experiments/vol_sale_v1/FINDINGS.md)) |
| **R593** | the same on BTC, ETH, SOL, XRP, paper, Fridays from October 2026 | frozen; looks from 2027-07-05 and 2028-04-05 ([protocol](../../experiments/vol_paper_v1/PREREG.md)) |
| **R594** | a contract on bitcoin's 30-day volatility paid the options' slope, held on the side that is paid | UNDECIDED: +6.7 bp a day of contract after costs (t 0.61), −3.1 since December 2024 ([findings](../../experiments/vol_slope_v1/FINDINGS.md)) |
| **R595** | the index's week (sold Thursday to Saturday, held Saturday to Monday) on Bitfinex's two contracts | UNDECIDED after costs, +17.6 bp a day of contract (t 1.99), +6.5 in 2026; LEFT before costs, +49 (t 5.56) ([findings](../../experiments/vol_week_v1/FINDINGS.md)) |
| **R596** | what a side costs on Hyperliquid's contract, crossing or waiting | recording; looks from 2027-01-25 and 2027-04-05 ([protocol](../../experiments/vol_cost_v1/PREREG.md)) |

## 4. The ladder
| Rung | State |
|---|---|
| a. straddle at the money, one week, hedged hourly | climbed on BTC, ETH (R409), SOL, XRP (R592) |
| b. cheaper hedge: bands (R410), venue without fees (R592) | climbed |
| c. choosing the weeks: by a forecast of volatility | climbed (R592): worse than selling always, on fresh weeks too |
| d. the whole strip of strikes (a variance swap), which removes the strike's noise | open; needs the far options' real prices |
| e. a bought far option that caps the loss | priced on R592's weeks ([figures](../../experiments/vol_paper_v1/results/design.txt)): a call and a put 25 to 40% away cost 38 bp a week on SOL, 73 on XRP, more than the four coins earn: size caps the loss instead |
| f. several coins, sizes by risk | four coins, a quarter each, in R593; by risk: open |
| g. real fills: a paper lane on Deribit's live book | R593 prices from public trades after the fact; a live book: open |

## 5. Kept
- **How often to remake the hedge** ([every rhythm, every starting hour](../../experiments/vol_sale_v1/results/hedge_rhythm.txt), weeks already read, December 2024 to September 2026). Once a day costs a quarter of the trades of every hour, but the result then hangs on the hour chosen: the four coins make −13 to +45 bp a week by the hour, on one account. A band (remake it when off by 0.05 to 0.10 coin) trades a third to a half as much as every hour, for about the same swings, and has no hour to choose.
  At the cost of a venue without fees every rhythm gives the same average, +32 to +41, and every hour swings the least.
- **The formula of the rhythm, derived and checked 2026-12-24** (same output). The hedge of a sold straddle buys after a rise and sells after a fall: it is a small trend rule. Remade every h hours it pays the variance seen every h hours, so gain(h) − gain(1) = 11.05 bp a point × (variance seen every hour − variance seen every h hours) ÷ (2 × volatility sold), in points a year.
  On four coins and h of 2 to 24 hours, the formula and the measured difference move together week by week (0.65 to 0.82). On average they agree on BTC, ETH and XRP (the gap is within one error or so); on SOL the measure is 12 to 25 bp under the formula (2 to 3 errors at 2, 4 and 8 hours), not explained: the formula weighs every hour alike, the option weighs the hours near its strike more. No coin gives a slow hedge a gain told from noise: ETH moves more over 8 hours than hour by hour (68.5 against 66.9 points), XRP and BTC less. The rhythm is chosen by cost and swings only.
- **Beside the trend book** ([output](../../experiments/vol_sale_v1/results/mix_trend.txt), weeks already read, both rules known to be good on them, so the averages are flattered). The sale (BTC and ETH, 2021 to September 2026, cost of a venue without fees) makes +21.7 bp a week, skew −0.6, worst month −840; the trend rule of [card E](../STRATEGY_BOOK.md), scaled 0.73 times to the same swings over the whole sample, +14.5, skew +2.8 (funding a flat 6 bp a day of long, 7 bp a fill). Their link is −0.19 (−0.06 by rank):
  half of each makes +18.1 with swings of 94 and a worst month of −436. Most of that calm comes from selling less, not from the trend: the sale alone, cut to the same swings, makes +13.7 with a worst month near −530. So the trend adds about 4 bp a week and 100 bp in the worst month.
  On the four coins since December 2024 the pair is no better than the sale for its swings (1.71 a year both). In the sale's worst weeks the trend makes +50 (error 47) against +10 in the others: no help shown.
- **Do buyers' orders say when insurance is dear?** Nicolae Gârleanu, Lasse Pedersen and Allen Poteshman, 2009 ("Demand-Based Option Pricing", [their draft](https://users.ox.ac.uk/~ofrcinfo/file_links/seminar_papers/Nicholae%20Garleanu%20DBOP.pdf), Table 2, read 2026-12-24): on the S&P 500, 1997 to 2001, volatility is dearer when customers' net demand is higher (t 4.7), and demand explains about a quarter of the excess.
  One look on R592's weeks, with takers' vega bought minus sold over 7 days: no help to a seller. On SOL and XRP (185 weeks) the gain before costs, as a share of the option's price, falls by 1.5% for +0.1 of net demand (t −2.11, all from XRP), while after costs the weeks of high demand make +64 bp against +45. Takers' orders of a week are not customers' positions: the paper's own variable was not tested.
- The history server of Deribit keeps about two years (seen 2026-12-24): R409's option data can no longer be fetched again; its weekly rows are the record.
- A sale is judged with its worst weeks: −628 (BTC) and −909 bp (ETH) of the coin in one week, that is −126 and −182 € for 2,000 € of coin.
- **The week of a volatility index, and its formula** ([output](../../experiments/vol_week_v1/results/formula.txt), 2026-12-24). An index of constant length T loses a day at its near end and takes one at its far end: ln(index) moves by (variance that enters − variance that leaves) ÷ (2 × variance in the window). With 30 = 4 × 7 + 2, the day that enters is two weekdays later.
  So the size falls as 1/T, hangs on T modulo 7, and lasts as long as week-ends stay quiet. Predicted before opening Cboe's files, and found: Friday to Monday the index of 9 days rises by 6.05% (error 0.50), that of 30 days by 1.62%, 93 days 0.46%, 180 days 0.15% (Monday × T: 54, 49, 43, 27; 80 if closed days were worth nothing).
  On Deribit's index the seven days follow the coin's own quiet days (correlation 0.70 to 0.84); since 2024 the size is the formula's too (slope 0.91 and 0.99), before that about twice as large. Not explained: the fall of Thursday was three times the formula's in 2021-2023.
  **Use:** a contract tied to such an index can be checked in one line: does its price know the day that enters? Bitfinex's did not ([R595](../../experiments/vol_week_v1/FINDINGS.md)). An option has a fixed date and no such week. Cost on Hyperliquid's contract: [R596](../../experiments/vol_cost_v1/PREREG.md).
  **Does the coin's own contract cover it?** ([output](../../experiments/vol_week_v1/results/hedge.txt), weeks already read, one ratio fixed before the look: the index's hourly slope on the coin over 90 days.) Hardly: the ratio is small (0.10 of bitcoin for 1 of volatility, 0.07 of ether), the swings fall by 3% (677 to 655 bp a week) and the worst week from −2,082 to −1,942. Size stays the only guard.
- **The week-end half alone, and the return to the mean** (2026-12-24, after R595; [half](../../experiments/vol_week_v1/results/weekend.txt), [return](../../experiments/vol_weekend_v1/results/policy.txt)). Bought Saturday 09:00 and sold Monday 09:00 UTC: +91 bp a week at 55 bp a side (t 2.41) against +123 for both halves, skew +2.2 instead of under zero, two crossings instead of four; -18 at today's books over the last 26 weeks. Frozen for weeks nobody has read: [R597](../../experiments/vol_weekend_v1/PREREG.md).
  **A sharper reading of a contract tied to an index:** its gain is the index's move less what the contract gives up. The first swings by 517 bp a week but has 287 weeks of past (+263, t 9.05); the second swings by 162 and needs only the new weeks. Read together they decide sooner than the contract alone.
  The index's return to its mean (0.03 to 0.06 of the distance a day, against daily swings of 5%) adds nothing to the week after costs on Deribit's index of 2022 to 2024.
- **Does the week-end purchase insure the sale of options?** ([output](../../experiments/vol_week_v1/results/pair_sale.txt), 93 weeks already read; recomputed by a critic.) Not shown. In the sale's ten worst weeks (SOL and XRP) the purchase (volatility of BTC and ETH) gained 4.0% of its own amount on average (error 1.9%), against 0.3% in the other weeks; but three week-ends carry most of it (0.7% without them), and adding it reduced neither the worst week (-589 to -595 bp at half size) nor the largest fall of the sum (725 to 1,498, on one and a half times the amount). A lead only; it needs its own weeks.

## Fees and outages read on the venue's own pages (2026-12-24)
- **Resting orders cost nothing on the dollar-settled options that do not end on a Friday** (BTC, ETH, SOL, XRP, HYPE, AVAX, TRX), for everyone, from 5 November 2026 to 31 January 2027 ([notice](https://insights.deribit.com/exchange-updates/0-bps-maker-fees-on-linear-daily-options/); the support page says 10 November). One-day options traded near the money on nearly every day since December 2024 on SOL (665 days) and XRP (587), counts only. BTC and ETH were read by O3b, O7b and R755; SOL and XRP were not.
- **The venue stopped twice on Friday 20 November 2026,** 16:09 to 16:34 and 19:13 to about 21:30-22:21 UTC, orders and balances out of reach ([its account](https://insights.deribit.com/exchange-updates/a-postmortem-of-our-november-20-2026-derivatives-trading-outage/)). A sale hedged elsewhere would have stood alone for up to three hours.
