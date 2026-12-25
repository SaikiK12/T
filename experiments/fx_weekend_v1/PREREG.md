# PREREG: `fx_weekend_v1` (R1401). Do the euro's and the yen's week-end contracts give back their drift when the currency market reopens?

- **Registry id:** R1401. **Family:** calendar. **Method:** M629 (parents M520, M563, M628; rounds R464, R530, R1400).
- **Written:** 2026-12-25 (UTC). The unread candles are on disk; only their dates, their counts and the number of drifts that reach the bar were looked at. Never edited after the freeze.

**In plain words.** The currency market shuts on Friday at 17:00 New York and reopens on Sunday at 17:00. On Hyperliquid (trade.xyz) and Lighter, contracts on the euro and the yen go on trading. Nobody can hedge them, so the price drifts by a few hundredths of a per cent. The question is whether that drift is given back when the real price returns, and whether the return pays the cost.

## What the lab already has
- **R464** ([findings](../xyzns_wknd_v1/FINDINGS.md)) played R462's fade on 14 contracts of trade.xyz together (indices, metals, energy, currencies): NULL, +2.7 bp a trade, error 9.5. One of its 40 side cells, currencies with no bar: +7.9 bp, 71% right, p 0.0001 on 49 trades from April to September 2026; +5.5 bp, p 0.06, in October and November. It was filed as an observation: "one cell of 40", cost too close, books not recorded.
- **Two things changed.** The books are recorded every hour since 15 November (`claude/xyz-books-data`; [six Sundays by hour](results/costs.txt)): in and out cost 3.9 bp on the euro and 4.6 on the yen at 5,000 dollars, fee included, where R464 assumed 5.8; on Lighter, which takes no fee, 1.9 and 5.0 at 1,000 dollars. And week-ends exist that nobody read: four-hour candles go back to 23 December 2025 on trade.xyz, hourly ones to 30 October 2025 on Lighter.
- **R1400** read the share contracts over the same winter: HOLDS, but fragile (the last trade before the hour carried much of it). So here the entry is the next trade only. (A candle's opening price is a real trade: it differs from the last close in 70% of trade.xyz's candles, and it was the first trade of the minute in 10 of 10 minutes compared with Lighter's raw trades.)
- Searched on 2026-12-25 (`seen_rounds.py --pages`: fx weekend perp; euro weekend; yen weekend; EURUSD Lighter; EURF0; every remote branch): no other page. Kraken's own currency contracts trade in 1 to 5% of the Sunday hours: left out.
- Outside: [Wang and Liu 2026](https://arxiv.org/abs/2611.41257), 421 American shares on 22 platforms: a week-end move of 1% on the contract goes with 0.59% on the share at Monday's opening, so 0.41 is given back. Shares, not currencies; no trading rule, no cost. No paper found on currencies.

## The mechanism, from the venue's own page
"Internal pricing is used from Friday 5:00 PM to Sunday 5:00 PM ET" ([currencies](https://docs.trade.xyz/perpetuals/markets/fx.md)): the reference price follows the contract's own order book, then "reverts to the externally derived price on the next tick" ([oracle](https://docs.trade.xyz/perpetuals/mechanics/oracle-price)). Lighter's rule was not read: **assumed** alike.
**Who pays:** those who push the contract on a day when nobody can hedge it. **Barrier:** the sums are small, and no bank quotes on Sunday. **What could make it false:** the drift is news, and the real price joins it.

## The rule
- **Week-ends:** the 24 from Friday 31 October 2025 to Friday 10 April 2026, all before R464's first.
- **Contracts:** euro and yen on trade.xyz, EURUSD and USDJPY on Lighter.
- **Drift:** last trade before the shut to last trade before Sunday 20:00 UTC, in logs. The shut is Friday 17:00 New York on Lighter; trade.xyz's four-hour candles give Saturday 00:00 UTC, two hours after it in winter, three in summer. A last trade over four hours old is no price.
- **Trade:** a drift of 10 bp or more is traded against. (About half of the drift came back on the read week-ends and the cost is about 4.5 bp, so 9 to 10 bp is the least that pays.)
- **Entry:** the first trade after Sunday 20:00 UTC. The market reopens at 22:00 UTC in winter, at 21:00 from 8 March. On Lighter that trade must come in an hour that ends before the reopening; on trade.xyz the four-hour candle does not say when, but it held 529 trades at the median on the euro and 625 on the yen (the platform's count, unread weeks).
- **Exit:** the last trade before Monday 00:00 UTC; on Lighter it must be after the reopening; a trade that finds no such print is left out, and their number is printed.
- **A week-end's number:** the plain mean of its trades, in bp of the amount. A week-end with no trade leaves the mean.
- **Cost, in and out:** 3.9, 4.6, 1.9 and 5.0 bp. Last winter's books were not recorded: doubled costs are printed beside. Payments of funding are left out (R464: under 1 bp).

## The answer
Two means decide, over the week-ends that traded: before costs and after costs. Bar: one-sided 5% of Student's law.
- **UNDECIDED:** under 10 week-ends traded, or anything not named below.
- **PAYS:** the mean after costs passes the bar.
- **RETURNS:** the mean before costs passes the bar, not the mean after costs.
- **ABSENT:** the mean after costs is under zero by the same bar: the most the return can be does not pay its cost.

Printed with no word: the last trade as entry, doubled costs, each contract, small and large drifts, the same trade a day earlier while the market is shut (if that pays as much, it is the bounce of a thin market, not the reopening), Lighter's two on R464's week-ends, Lighter's six thin pairs, Bitfinex's euro and pound since September 2020 by year (the mechanism on another platform; its book was empty on 25 December 2026, so no money there), every trade.

## Power ([output](results/design.txt))
trade.xyz's two contracts on R464's week-ends to September, with this rule: +12.1 bp before costs (t 3.4, deviation 13, 14 week-ends), +7.7 after; from the last trade +11.4; the day-earlier control +1.0, error 4.4: too wide to exclude a bounce of a few bp. **These are the kindest weeks:** R464's October and November gave +5.5 before costs with no bar, about 1 after. 15 of the 24 unread week-ends have a drift of 10 bp or more (29 trades). The 14 drawn again by 15:

| Part of the 12.1 bp that is real | PAYS | RETURNS | UNDECIDED | ABSENT |
|---|---|---|---|---|
| all | 72% | 26% | 2% | 0% |
| half | 9% | 43% | 45% | 3% |
| a quarter | 1% | 18% | 67% | 14% |
| none | 0% | 3% | 60% | 37% |

**What it cannot see:** half the gain says PAYS one time in eleven, and no gain at all says UNDECIDED six times in ten. Fourteen week-ends are a short sample to draw from; four contracts on two currencies are at most two bets a week-end.

## Yield if it is what was seen
Between about 1 bp of the amount (R464's autumn) and 7.7 (its summer), on about 31 week-ends a year. With contracts for 5 times the capital: 0.4 to 3.3 bp of capital a day, 0.08 to 0.65 € on 2,000 €; for 10 times, 0.17 to 1.31 €, beside 0.24 € for cash. At 10 times a week-end swings by 1.3% of the capital, and a currency that opens 1% against the trade costs 10%. The margin is used four hours a week.

## Forecast
Calendar family: 14% of its rounds passed. What lifts it: the same sign on two separate samples (R464), the mechanism written in the venue's rule, and two sister tests on shares. Against: it was picked as one cell of 40, and I looked at six clocks and four bars on R464's week-ends before writing this rule.
All 0.25, half 0.35, a quarter 0.15, none 0.25 gives **P(PAYS) = 0.21, P(PAYS or RETURNS) = 0.46.**

## What each word changes
- **PAYS or RETURNS:** a forward page is written the same day on the recorded books (real quotes, week-ends from 15 November 2026 on, sealed until then), alone judge of money. After RETURNS only, that page asks for a drift at least twice the cost.
- **ABSENT:** the currency line closes on these two platforms.
- **UNDECIDED:** the forward page is written only if the mean after costs is above zero.

## It failed because (written before)
1. Few drifts reach 10 bp in a quiet winter, and one week-end carries the mean.
2. Christmas and New Year week-ends: thin books, prices hours old.
3. In winter the entry comes two hours before the reopening instead of one, and trade.xyz's start comes two hours after the shut: part of the drift is not seen.
4. The two platforms were young; their week-end price may have been set by one market maker who followed another 24-hour price, so it drifted little or for good reasons.

## Data
Public interfaces, fetched by `python scripts/fetch_fx_perps.py` on 2026-12-25, private copy in `data/fx_perps` (git-ignored), nothing after 2026-09-30. Then `python scripts/run_fx_weekend.py read`, once.
Trials: 25 (one here, twenty-four looks at R464's week-ends). Frozen inputs: `inputs.json`.
