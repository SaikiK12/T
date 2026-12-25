# PREREG: `twin_weekend_v1` (R1402). When two near-twin contracts drift apart while their markets are shut, does the gap close at the reopening?

- **Registry id:** R1402. **Family:** calendar. **Method:** M630 (parents M520, M563, M628, M629; rounds R464, R530, R1400, R1401).
- **Written:** 2026-12-25 (UTC). The unread candles are on disk; only their dates and which pairs have prices were looked at. Never edited after the freeze.

**In plain words.** The S&P 500 and the Nasdaq, the two oils, gold and silver, platinum and palladium, the euro and the yen: each pair moves nearly together. Their real markets are shut from Friday to Sunday evening. On Hyperliquid (trade.xyz) and Lighter, contracts on them go on trading. The move the two share is news and stays. The question is whether the gap that opens between the two is noise, given back when the real prices return. The trade buys the one that lags and sells the one that leads, for four hours, once a week.

## What the lab already has
- **R464** ([findings](../xyzns_wknd_v1/FINDINGS.md)) played these contracts one by one, from April to November 2026: NULL (+2.7 bp a trade, error 9.5), the six autumn week-ends of this page included. It never took one against the other.
- **R1401** ([findings](../fx_weekend_v1/FINDINGS.md)), tonight, played the euro and the yen one by one on unread week-ends: UNDECIDED. Cut after the read, the euro-against-yen part had come back in four samples (0.62 to 0.82 of it), the dollar's part had not. That is where this page comes from.
- **R530 and R1400** do the same thing on shares: each contract against the median. R465: the plain fade gave nothing where the version against the median paid.
- **R434** (WTI on two platforms, by the second) is another question. **R459** (oil on Lighter, forward) is sealed from 13 November 2026: nothing after 9 November is asked for here.
- Searched on 2026-12-25 (`seen_rounds.py --pages`: SP500 XYZ100; WTI Brent weekend; gold silver weekend; relative weekend drift; pair weekend fade; every remote branch): nobody took these pairs across a week-end.
- Outside: [Wang and Liu 2026](https://arxiv.org/abs/2611.41257) on shares: 59% of a contract's week-end move is found in the share on Monday. No paper found on pairs.

## The mechanism, from the venue's own pages (read 2026-12-25)
[Commodities](https://docs.trade.xyz/perpetuals/markets/commodities.md): external prices "from Sunday 6:00 PM ET to Friday 5:00 PM ET"; [currencies](https://docs.trade.xyz/perpetuals/markets/fx.md): from Sunday 5:00 PM. In between, the reference follows the contract's own order book, then "reverts to the externally derived price on the next tick" ([oracle](https://docs.trade.xyz/perpetuals/mechanics/oracle-price)). [Indices](https://docs.trade.xyz/perpetuals/markets/equity-indices/us.md): "23/5 (Sunday 6:00 PM ET through Friday 5:00 PM ET". [Lighter](https://docs.lighter.xyz/trading/internal-pricing-mechanism.md) does the same: "internal pricing takes over when those prices become stale", an average with a time constant of 30 minutes.
**Who pays:** those who push one contract alone on a day when nobody can hedge it. **Why the pair:** news on oil moves both oils; an order moves one. **Barrier:** the gap is 10 to 40 bp, once a week; it was worth nothing before fees fell to 1 bp a side or zero. **What can end it:** a market that no longer shuts. The CME opened its one-ounce gold contract at the week-end on 24 July 2026 and its 100-ounce silver on 11 September ([Kitco](https://www.kitco.com/news/article/2026-09-14/cmes-247-silver-futures-debut-15-million-traded-first-weekend)); it gave up the same for oil in October ([Bloomberg](https://www.bloomberg.com/news/articles/2026-10-02/cme-shelves-plans-for-24-7-oil-contract-after-industry-pushback), title only).

## The rule
- **Pairs, amounts per dollar** (each leg weighs the same risk, from the four-hour moves of April to September), **cost in and out** (fee, and the recorded books at 5,000 dollars, [table](results/costs.txt)): S&P 500 0.63 / Nasdaq 0.37, 2.2 bp; WTI 0.48 / Brent 0.52, 2.6; platinum 0.51 / palladium 0.49, 10.7; euro 0.61 / yen 0.39 (bought together, the yen being quoted the other way round), 4.2: all on trade.xyz. Gold 0.67 / silver 0.33 on Lighter, 1.2 (10,000 dollars; on trade.xyz gold still pays the full fee).
- **Gap:** first leg's move times its amount, minus the second's, from the last trade before Saturday 00:00 UTC to the last trade before Sunday 20:00 UTC, moves in logs. A last trade over four hours old is no price.
- **Trade:** a gap of twice the pair's cost or more. (About 0.6 of the gap came back, so 1.7 times the cost is the least that pays.)
- **Entry:** the first trade after Sunday 20:00 UTC. **Exit:** the last trade before Monday 00:00 UTC. The markets reopen between the two, at 22:00 or 23:00 UTC (currencies an hour earlier). On Lighter, whose candles are hourly, the entry must come before the reopening and the exit after.
- **A week-end's number:** the plain mean of its trades, in bp of a pair's amount, both legs counted. A week-end with no trade leaves the mean.
- Payments of funding are left out (four hours).

## The weeks
- **Never read as pairs:** 24 week-ends from Friday 31 October 2025 to 10 April 2026, and 6 from 2 October to 6 November 2026, when R464 had read the contracts one by one. 26 have prices: gold and silver 20 (the first season only: they no longer shut), platinum and palladium 12, the oils 12, the indices 10; euro and yen the 6 of the autumn only (R1401 read the others). The word without the autumn is printed.
- **Used to write the rule** (the pairs' amounts, the 0.6, the bar): the 24 week-ends from 17 April to 25 September 2026, on trade.xyz, gold and silver included. It comes after most of the unread weeks: a test of the rule, not a record anyone could have made then.

## The answer
Two means decide, before costs and after costs. Bar: one-sided 5% of Student's law.
- **UNDECIDED:** under 15 week-ends traded, or anything not named below.
- **PAYS:** the mean after costs passes the bar.
- **RETURNS:** the mean before costs passes the bar, not the mean after costs.
- **ABSENT:** the mean after costs is under zero by the same bar.

Printed with no word: the last trade as entry, doubled costs, the two seasons, each pair, the share given back of the gap and of the common move, without one pair, the same trade a day earlier while the markets are shut, the oils and platinum on Lighter, gold and silver on trade.xyz at its full fee, every trade.

## Power ([output](results/design.txt), [looks](results/looks.txt))
The 24 week-ends of the summer with this rule (gold and silver from trade.xyz's candles at Lighter's cost): **+7.1 bp after costs (t 3.9, deviation 9)**, +10.3 before; the five pairs above zero, +3.3 to +15.4; a day earlier +0.3. It fell: +9.6 to 3 July, +4.5 after. The gap comes back by 0.48 to 0.97 in the five pairs (each over three errors), the common move by −0.44 to +0.36. The return sits in the four hours of the reopening, not in the rest of the week-end; a gap of the same length opened in the week does not close.
Drawn again with the pairs each unread week-end has:

| Part of the return that is real | PAYS | RETURNS | UNDECIDED | ABSENT |
|---|---|---|---|---|
| all | 88% | 11% | 1% | 0% |
| half | 17% | 35% | 48% | 1% |
| a quarter | 2% | 12% | 77% | 8% |
| none | 0% | 2% | 70% | 28% |

**What it cannot see:** half the return says UNDECIDED one time in two, and no return at all seven times in ten, because the early week-ends hold one pair, not five. The draws come from the quiet summer; the first months of 2026 shook gold and silver far more.

## Yield if it is what was seen
7.1 bp of the amount, 52 week-ends a year: 1.0 bp a day. With pairs for 5 times the capital: 5 bp of capital a day, **1.0 € on 2,000 €**; for 10 times, 2.0 €; cash 0.24 €. From 10 July on, 4.5 bp: 0.64 and 1.3 €. At 10 times a week-end swings by 0.9% of the capital; the worst of the summer was −0.7%, the skew +0.6, the best week-end a fifth of the total. The best week-ends chose the rule: half is the honest expectation. **Room:** in those four hours the indices trade 43 and 54 million dollars at the median, the oils 63 and 31, gold and silver 6 and 25; platinum, the euro and the yen 0.3 to 0.6, palladium 0.04: the last two pairs are for small sums only.

## Forecast
Calendar family: 14% of its rounds passed. What lifts it: five pairs with the same sign, a control without gain, three sister tests (R1400, R465, R1401's cut), a written mechanism. Against: the summer was read with some thirty looks, it faded from July on, and the early weeks rest on gold and silver.
All 0.35, half 0.35, a quarter 0.10, none 0.20 gives **P(PAYS) = 0.37, P(PAYS or RETURNS) = 0.55.**

## What each word changes
- **Any word but ABSENT:** a forward page is written the same day on the recorded books (real quotes at both ends, week-ends from 15 November 2026 on, sealed until then). It alone judges money.
- **ABSENT:** the summer's return was the summer's; the row is closed on these pairs.

## It failed because (written before)
1. Gold and silver broke their usual ratio in January and February 2026: silver moves twice gold in calm weeks, three times in a rush, so the gap was news.
2. Lighter's gold and silver were new in November 2025: prices hours old, one market maker.
3. In winter the markets reopen at 23:00 UTC, one hour before the exit: part of the return is still to come.
4. The oils: a week-end's news does not move both alike.

## Data
Public interfaces, fetched by `python scripts/run_twin_weekend.py fetch` on 2026-12-25, private copy in `data/twin_perps` (git-ignored), nothing after 2026-11-09 04:00 UTC. Then `python scripts/run_twin_weekend.py read`, once.
Trials: 31 (one here, thirty looks at the summer). Frozen inputs: `inputs.json`.
