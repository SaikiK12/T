# R595 / M623 `vol_week_v1`: a volatility index has a week; does a real contract leave it in its price?

Owner, 2026-12-24: « des frais qui sont hyper bas. Et au final, qu'est-ce qui marcherait ». Found while reading [R594](../vol_slope_v1/FINDINGS.md).

## Why now
- **The index has a week, every year.** Deribit's 30-day volatility index, 09:00 UTC to 09:00: Thursday to Saturday it falls, Saturday to Monday it rises, in each of the six years 2021-2026, on bitcoin and on ether (24 of 24 figures; 2026, logs: −166 and +151 bp, −157 and +138). Same weeks as this test, both coins: +371 bp a week for the side that follows it, deviation 648.
  **The days were chosen on years that include this test's.** Before April 2024 alone they would have been the same, and larger (598 bp a week on bitcoin, 475 on ether, against 398 and 344 since). So the index's week is known; what is unknown is the contracts' price.
- **The mechanism (assumed; computed from the coins' own moves by day, it has a link of 0.91 and 0.83 with the seven daily means).** The window of 30 days loses the day that passes and gains one 30 days later. From Thursday to Saturday it loses busy days and gains week-end days, which move about half as much.
- **The field:** on the VIX, Maria Gonzalez-Perez and David Guerrero (2013, North American Journal of Economics and Finance 25) measure a week too; futures on the VIX hold it in their price already, so nothing is left there (as summed up by CXO Advisory; paper not read).
- **The contracts.** Bitfinex lists perpetuals on Volmex's indices of bitcoin (BVIV) and ether (EVIV) since 3 April 2024, paid in dollars (USDT), no trading fee since 17 December 2025 ([fees page](https://www.bitfinex.com/fees), read today).
  Payment every 8 hours: nothing while the average distance to the index is under 5 bp, 25 bp at most ([fields](https://docs.bitfinex.com/reference/rest-public-derivatives-status-history): "Range in the average spread that does not require a funding payment", "Funding payment cap").
- **Who would leave it, and why.** The makers of a small market quote around the index and do not look a day ahead; a fund cannot place enough to care (7,000 dollars a day traded on BVIV, 200 on EVIV). If they do look ahead, the contract's price stays smooth, the index moves alone, and this test shows nothing.
- **The lab:** `seen_rounds.py --pages` finds no page on BVIV, EVIV or Volmex, and none on the week of a volatility index.

## The rule (`scripts/run_vol_week.py`)
1. Each Thursday 09:00 UTC sell one unit of each contract; Saturday 09:00 buy two (now long one); Monday 09:00 sell it. Flat the rest of the week. Half the money on each contract.
2. Price: the middle of the contract's book, first record at 09:00 or in the ten minutes after; a week lacking one of the three on a contract is left out for that contract, and the other then holds all the money; those weeks are counted. A payment whose rate is not shown counts as zero, and is counted too.
3. Gain of a week = (1 − Saturday ÷ Thursday) + (Monday ÷ Saturday − 1) + payments received or paid at 00, 08 and 16 UTC while held (positive: a long pays). The rate is the average distance of the eight hours that end there, less 5 bp, 25 at most ([blog](https://blog.bitfinex.com/?p=17931)); the venue shows it during the next eight hours, checked in [design](results/design.txt). Read eight hours earlier: given beside.
4. Cost: four sides a week at 55 bp: half the spread measured today (44 bp on BVIV, 50 on EVIV) and the depth for 1,000 dollars (assumed 5 to 10); no fee, as a holder today would pay. The spreads of the past are not in the data; [design](results/design.txt) gives the distance between trades and the middle.

The days and the hour come from Deribit's index at the hour R594 used; no other days or hours were tried on the contracts, and no move of them has been looked at: only dates, counts, spreads and terms.

## The answer (Thursdays 4 April 2024 to 24 September 2026, one read)
- **PAYS:** mean after costs with t ≥ 2 (2 lags) and above zero in 2026.
- **ABSENT:** mean after costs at or under zero. **UNDECIDED:** the rest.
- **A second word, before costs, on the same weeks:** LEFT if the gain before costs has t ≥ 2 (the makers leave the week in the price), NOT SEEN otherwise.
- Beside, no word: costs twice, 2026 and before, each contract, each half of the week, without the payments, the index behind the contracts, and all 24 starting hours.

**Power** ([design](results/design.txt)): if the contracts leave none of the index's week in their price, PAYS 0%, ABSENT 100%, LEFT 3%; half, PAYS 1%, ABSENT 73%, LEFT 91%; three quarters, PAYS 18%, ABSENT 15%, LEFT 100%; all of it, PAYS 74%, UNDECIDED 26%. The test sees very well whether the week is left, and badly whether it pays more than 220 bp of costs.

**What follows.** PAYS: a paper lane on the live contracts (Bitfinex, and Hyperliquid's `mkts:BVIV` from 2027-01-20), with real books at the hours of the rule, before any money. UNDECIDED: the same lane, on Hyperliquid's contract alone. ABSENT and LEFT: too dear to cross; open only as resting orders, registered with what they would need to save. ABSENT and NOT SEEN: closed, for Hyperliquid's contract too unless its own page gives a reason.

## It failed because…
1. The makers' price already looks ahead: the middle stays smooth and the premium swings instead.
2. The payment gives back what the price leaves, up to 75 bp a day.
3. The middle shown is not a price one can trade: quotes were wider, old or absent, in 2024 and 2025, and 55 bp rests on one look today. A pass can be false this way; the paper lane is there to see it.
4. Volmex's index mixes venues and expiries differently from Deribit's and its week is weaker.
5. One week of panic (short from Thursday) takes months of gains.

## Forecast
PAYS 0.14, ABSENT 0.62, LEFT 0.50. Volmex's own index above 250 bp a week 0.70. (Share of the week left in the price: under a quarter 0.4, half 0.2, three quarters 0.2, all 0.2; cut because Volmex's index may have a weaker week.)
