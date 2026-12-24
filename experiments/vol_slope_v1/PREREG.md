# R594 / M622 `vol_slope_v1`: does the slope of the price of volatility pay the side that receives it?

Owner, 2026-12-24: « des frais qui sont hyper bas. Et au final, qu'est-ce qui marcherait »; dynamic rather than static (2026-12-22).

## Why now
- **A new contract.** Since 21 September 2026 Hyperliquid lists `mkts:BVIV`, a perpetual on bitcoin's 30-day implied volatility (Volmex's index). One order of a few hundred dollars replaces an option and its hedge.
- **Its rule, read on 2026-12-24** (`{"type":"perpDexs"}` at api.hyperliquid.xyz/info; [actions of the deployer](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/hip-3-deployer-actions)): payment per 8 hours = premium + clamp(rate − premium, ±0.0003), and the deployer changes the rate often: −0.00109911, then −0.0010982 minutes later, where its four other contracts keep a fixed +0.0000456621. About −33 bp a day.
  Read as the slope of the price of volatility, turned down that day (assumed: its own documents were not found). The payment equals that rate only when the contract trades within 3 bp of it; at no premium it is 9 bp a day at most. What a holder is paid is therefore mostly the premium buyers and sellers leave, which should settle at the slope they expect.
- **Who pays, and why.** When volatility is calm, the price of volatility rises with the date: buyers of protection pay for later months. A contract that pays the slope makes the long pay the short. After a shock the slope turns and the short pays the long. If the index then moves by less than the slope says, the side that is paid keeps a premium.
- **The field.** David Simon and Jim Campasano (2014, "The VIX Futures Basis: Evidence and Trading Strategies"; abstract only, the paper's copy did not open): on the S&P 500's volatility, 2006-2011, the slope does not forecast the index and does forecast the futures' returns; short when it slopes up, long when down.
- **The lab.** Nothing on the slope (`seen_rounds.py --pages`: DVOL, VIX contango, variance swap): R209 used the index to time the coin, R411 against realised volatility; R241 held SVXY by the VIX slope and lost after costs. **What I know already:** the index's level, swings and mean move (+7 bp a day over the test's days: an index that goes nowhere gains half its variance when held at a constant amount). With the mean payment (design.txt) that already gives about what always being short earned: near +25 bp a day before costs, with an error near 11. So a gain before costs is expected; what nobody here has seen is whether the index moves with the slope, and what turning adds.

## The rule (`scripts/run_vol_slope.py`)
1. **Index:** Deribit's 30-day volatility index at 09:00 UTC (close of the hour from 08:00), bitcoin; ether beside.
2. **Payment of day D, share of the amount, long to short:** ln(volatility of the 30 days that start in 7 days ÷ volatility of the next 30 days) ÷ 7. From Deribit's option trades of 08:00 to 09:00 UTC: strikes within half a usual move of the index printed with the trade (volatility between 5 and 400), calls and puts together, the median volatility of each expiry with two trades or more, total variance joined by straight lines from zero at day 0. Cut at its 1% and 99% (measured days only). A day without it keeps the last one, five days at most, then zero.
3. **Before December 2024** the server holds no options: the payment is rebuilt by a line fitted on the later days from seven things known at 09:00 since 2021 (log of the index against its mean of 5, 20, 60 and 250 days; log of the coin's realised volatility of 1, 7 and 30 days, hourly, against the index). Fitted on one half of the later days and judged on the other, it has a link of 0.69 and 0.70 with the slope and its sign 78% and 91% of the time. So on these days the rule is one on the index's level and the realised volatility: a gain that comes only from them is the index coming back, not the slope, and the page of results says so. The line and the cuts use later days, never the index's next move.
4. **Side:** short when the mean payment of the last five days, today included, is above zero, long when under. One unit always held, brought back to one unit each day. No threshold was tried against a gain; five days was chosen on the number of turns.
5. **Gain of the day** = side × (the index's move from 09:00 to 09:00 − the payment). **Costs:** 65 bp of what is traded: half the spread and the depth for 3,000 dollars (40 and 69 bp, one look on 24 December 2026) and a fee of 9 (assumed: twice the base 4.5), all included.

## The answer (bitcoin, 28 November 2021 to 29 September 2026, 1,767 days, the first four flat; one read)
- **PAYS:** mean after costs with t ≥ 2 (5 lags) and above zero on the days since December 2024.
- **ABSENT:** mean before costs at or under zero. **UNDECIDED:** the rest.
- Beside, no word: ether; costs twice; the two windows; years; days long and short; always short, and the rule less always short, which is what turning is worth; what the index does for 1 of slope (about 1: the slope tells the truth; about 0: it is all premium).

**Power** ([design](results/design.txt); the index's moves, their mean kept, slid at random against the payments): if the index does none of what the slope says, PAYS 73%; a quarter, 49%; half, 26%; all of it, 4%.

**What follows.** PAYS: a paper lane on the contract itself, with the payments really made, frozen before anything of it is read, not before 2027-01-20 (Hyperliquid's payments are sealed until then); size at most a fifth of the capital, since the index rose 39% in one day. UNDECIDED: the coefficient of the slope is given with its error, and the lane is registered as open. ABSENT: closed for this contract.

## What the test cannot say
The real contract pays by the premium at which it trades, not by my slope; its index is Volmex's, not Deribit's; its spread is wide and its size small (2 million dollars at most); it has existed three months. A pass says that the mechanism pays, not that this contract does.

## It failed because…
1. The index does come back as the slope says: crypto's volatility is quick, and its sellers many.
2. The short side is paid 35 bp a day and loses it in three days of shock.
3. The rebuilt payments before December 2024 are wrong when volatility was 80 rather than 45.
4. One unit rebalanced each day sells after a rise: a short pays half the variance, 8 to 14 bp a day.

## Forecast
The index does none, a quarter, half or all of what the slope says: 0.25, 0.25, 0.3, 0.2. PAYS 0.33 (0.39 by the table, cut for a family that passed 1 of 16). The rule beats always short, bitcoin, after costs: 0.55. Coefficient on the days with options under one half 0.55. On ether, mean after costs above zero 0.70.
