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
| **R592** | R409's rule on SOL and XRP, hedge at the cost of a venue without fees; and only when dear by Corsi's formula | see its [findings](../../experiments/vol_sale_v1/FINDINGS.md) |

## 4. The ladder
| Rung | State |
|---|---|
| a. straddle at the money, one week, hedged hourly | climbed on BTC, ETH (R409), SOL, XRP (R592) |
| b. cheaper hedge: bands (R410), venue without fees (R592) | climbed |
| c. choosing the weeks: by a forecast of volatility | tried on seen weeks: worse than selling always; second line of R592 |
| d. the whole strip of strikes (a variance swap), which removes the strike's noise | open; needs the far options' real prices |
| e. a bought far option that caps the loss | open; its cost was never measured here |
| f. several coins, sizes by risk | after R592 |
| g. real fills: a paper lane on Deribit's live book | open |

## 5. Kept
- The history server of Deribit keeps about two years (seen 2026-12-24): R409's option data can no longer be fetched again; its weekly rows are the record.
- A sale is judged with its worst weeks: −628 (BTC) and −909 bp (ETH) of the coin in one week, that is −126 and −182 € for 2,000 € of coin.
