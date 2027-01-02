# FINDINGS: `far_still_v1` (R1447). In November, those who waited far from the fair price were still paid

**Word: STILL PAID** ([read](results/read.txt), 31 December 2026, once). It decides no stake: R1425 (June 2027) and R1444 do.

| Closure (2026) | bp a fill after costs | Fills | Small accounts that really waited there |
|---|---|---|---|
| 14-15 November | +166 | 31 | +134 bp, 75% of 339 above zero |
| 21-22 November | +261 | 41 | +429 bp, 85% of 148 |
| 28-29 November | −29 | 24 | −47 bp, 41% of 137 |
| **Mean** | **+133** | 96 | +172 bp, 70% of 624 |
| 49 closures that chose the rule | +167 | 16 a closure | +116 bp, 68% of 5,409 |

- **What it says.** The gain had not gone in the three week-ends after the last ones we had read. It is about four fifths of the past mean, with an error of 85 bp: three closures of one month cannot tell four fifths from a half.
- **Checked by a critic's own program:** same values. Without the contract that helps most +127, without the largest waiting account +132, without the four hours that weigh most (Sunday evening, 15 November) +100; counting only fills of 700 dollars or more, +133. The small accounts' +172 is a mean of closures: account by account it is +164, the middle one +70.
- **What it does not say.** Not that 2,000 euros earn it: R1425 holds two orders at a time, not every fill of the platform. Nothing about December: from 11 December an American market quotes shares all week-end (Bruce), and those week-ends are sealed for R1416.

## Seen on the way, on the 49 closures already read (they chose the rule: a description, not a proof)
- **Would our orders have been served? Nearly all** ([replay](results/served.txt), done again by a critic's own program). At least 700 dollars traded beyond the price of 244 of R1425's 265 past orders. With those alone the account is +175 bp a closure (t 4.4) against +196; sold at the average price of the last half hour, +167. Arriving one minute late changes nothing; five minutes late and refused when the price had already gone past, +129. The lab feared a third less (the formula from Kraken gave 126). Without the five best contracts +113; without the three best closures +128. R1430 still asks it on 2027's closures. Nothing shows what others would do on seeing our order.
- **Who pays** ([accounts](results/who.txt); done again by a critic's own program). Accounts that mostly took lost 8.51 million dollars in 49 closures, 7 bp of what they traded, in three closures of four. Accounts that mostly waited gained 6.76 million, 5 bp, in 67% of closures; a large part goes to few: without the five that won most, +2.29 million (t 1.4). Keeping only those that still held at the end triples the takers' loss per dollar and quadruples the waiters' gain: leaving early may depend on the result, so those figures (−21 and +21 bp) are not quoted alone.
- **There is no taker to avoid** (TAKER1): forced or not, small or large, opening or closing, they all leave 155 to 223 bp to whoever waited at 200 bp or more; a taker's past says nothing of the next closure (rank link 0.00).
- **Small accounts do it already.** 3,235 people waited at 150 bp or more with 300 to 20,000 dollars: +122 bp of those dollars after their real fees, 72% of their closures above zero, one in twenty lost 240 bp or more. The same fills held to Monday would have given +174.
- **The large ones.** One account that waits and keeps gained 1.98 million in 45 closures, another 0.91 in 21. Of 53 accounts already good over the first half (t 2 or more), 75% were above zero over the second, against 55% of all.

## What could make this wrong
1. The copy is a third party's; its dollars were compared with the venue's own candles on 971 bars (median ratio 1.000), not its accounts. 2. "Small accounts" are chosen by what they traded, not by what they earned, but the same person may hold several. 3. Positions taken before Saturday are not counted. 4. Two closures of three make the word.

## Forecast
P(STILL PAID) was 0.55: happened. Now P(SERVED after a PAYS) rises from about 0.6 to 0.85 in my own judgement; the frozen forecasts stay as written.
