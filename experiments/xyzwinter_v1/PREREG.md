# PREREG: `xyzwinter_v1` (R1400). Was the week-end return of trade.xyz's stock contracts there before the weeks that showed it?

- **Registry id:** R1400. **Family:** calendar. **Method:** M628 (parents M563, M515; rounds R462, R465, R530).
- **Written:** 2026-12-25 (UTC), before any winter price was fetched. Never edited after the freeze.

**In plain words.** On Hyperliquid, contracts on American stocks trade all week-end while the stocks themselves are shut. Each contract drifts alone; when outside prices come back on Sunday evening, part of the drift is given back. R530 buys what fell most against the others, sells what rose most, for three hours. It is on paper since 4 December 2026 and cannot answer before spring 2027. Its evidence is 24 week-ends of 2026, all after April. Eighteen week-ends from December 2025 to April 2026 were left out because hourly candles do not go back that far. Four-hour candles do.

## What the lab already has
- **R462** ([findings](../xyzwknd_v1/FINDINGS.md)), May to November 2026, 76 contracts: the fade of the week-end's move pays. **R530** ([protocol](../xyzbal_fwd/PREREG.md)): the balanced form. On R462's 24 week-ends it gave +49.0 bp of the gross amount before costs and +41.2 after 7.85 bp (t 5.8): +47.5 on the 18 to September, +22.2 on the 6 of October and November ([computed here](results/design.txt) from R462's table; R530's page has 23 week-ends, without 1 May, hence its +52.0 and +22.2).
- **R465** ([findings](../ltwknd_v1/FINDINGS.md)) read the sister contracts on Lighter, from May to November and on the 8 week-ends from 27 February to 24 April 2026. On those 8 the plain fade gave nothing on Sunday evening; the version against the median gave +47.7 bp a trade on average (55 trades, p 0.07). **So 8 of the 18 week-ends were seen through another venue's prices;** the 10 from 5 December to 20 February were not seen on any. The answer gives both groups.
- Searched on 2026-12-24 (`seen_rounds.py --pages`: weekend xyz 4h; weekend xyz 2025-12; weekend fade trade.xyz oracle; every remote branch): nobody read these week-ends on trade.xyz.
- R475 read daily marks of these contracts at 16:00 New York since listing, for their funding. No week-end move.

## The mechanism, from the venue's own pages (read 2026-12-24)
- From Friday 20:00 to Sunday 20:00 New York the reference price has no outside source: it follows the contract's own order book, by an average with a time constant of one hour from 21 November 2025 to 30 April 2026, thirty minutes since ([changes](https://docs.trade.xyz/perpetuals/changelog/oracle-time-constant-updates)). "When external inputs resume, the oracle reverts to the externally derived price on the next tick" ([page](https://docs.trade.xyz/perpetuals/mechanics/oracle-price)).
- The hour of return was Sunday 20:00 until 13 August 2026 ([change](https://docs.trade.xyz/perpetuals/changelog/equities-internal-session-hours)). The page does not say since when; that it held in the winter is **assumed**.
- **Who pays:** those who push one contract on a day when nobody can hedge it. **Why it may be left:** the size is small, and the risk cannot be laid off until Sunday evening.

## The rule (R530's, at the three instants that four-hour candles give)
- **Week-ends:** Friday and Monday are full days in New York: 18, from 5 December 2025 to 24 April 2026.
- **Contracts:** R462's 76. One counts from seven days after its first candle, with a trade in each candle that ends at the three instants. The third is known only after the entry: the number of contracts it removes is printed. The 76 are the list of November 2026: a contract of last winter withdrawn since is missing. 10 contracts on the first week-end, 23 at the end of February (counts, seen).
- **Move:** last trade before Saturday 00:00 UTC to last trade before Monday 00:00 UTC, in logs.
- **Book:** buy every contract 50 bp or more under the week-end's median move, sell every one 50 bp or more above, the same amount on each side. A week-end with under 5 contracts or an empty side is not traded and leaves the mean; it is not counted as zero.
- **Exit:** last trade before Monday 04:00 UTC. A position gives exit / entry − 1 (sign turned for a sale).
- **What differs from R530.** Winter (to 27 February): entry at 19:00 New York exactly as R530, start one hour early (Friday 19:00), exit one hour late (23:00). From 13 March: start exact (6 March still starts at 19:00: New York changed its clocks on the 8th); from 6 March entry at 20:00, the last trade before outside prices return, exit at midnight. Funding is left out (+1.1 bp in R462).
- **Cost:** 7.85 bp a round trip, R530's. Last winter's books were not recorded, so doubled costs, and the full fee of 9 bp a side that ruled before the discount, are printed beside.

## The answer
One number decides: the mean of the traded week-ends (18 at most) after costs, at the last trade before each instant.
- **Under 12 traded week-ends:** UNDECIDED, whatever the mean.
- **HOLDS:** t at or above the one-sided 5% bar of Student's law (1.74 with 18 week-ends, 1.80 with 12), and the mean after costs is positive too when the entry is the next trade after the instant. (One week-end alone cannot give it: with nothing in the other 17, t is 1.)
- **ABSENT:** the mean is zero or less.
- **UNDECIDED:** anything else.

Printed with no word: both seasons, both groups of week-ends, doubled costs, the old fee, without the crypto companies, without each of the five contracts that weigh most, each week-end.

## Power, from the seen week-ends at the same instants ([output](results/design.txt))
The same 25 contracts, May to September 2026: +33.7 bp a week-end after costs (t 3.2, deviation 43, 17 week-ends); from the next trade +26.9. Drawn again by 18:

| Part of the gain before costs that is real | HOLDS | UNDECIDED | ABSENT |
|---|---|---|---|
| all | 93% | 7% | 0% |
| half | 37% | 53% | 10% |
| a quarter | 11% | 50% | 39% |
| none | 1% | 22% | 77% |

**What it cannot see:** a gain of half the size gives a word one time in two. The draws take week-ends as unlinked, the winter as quiet as the summer, and 25 contracts where December had 10 to 16: the true power is a little lower. The seen week-ends have New York's summer clock, so there too the entry falls on the minute when outside prices return.

## Yield if it is what was seen
At 2.9 euros of contracts per euro of capital (half bought, half sold; swings of 1% of the capital a week-end) and 45 week-ends a year: 33.7 bp is 12.0 bp of capital a day, 2.41 € on 2,000 €, beside 0.24 € for cash. About 12 to 30 orders of 200 to 500 dollars, for three or four hours.

## Forecast
Calendar family: 14% of its rounds passed. Three things lift it: the same rule paid on 24 later week-ends, the sister venue's relative version had a positive mean over 8 of these, and the mechanism is written in the venue's rule. Against: only large names, which paid less in R462 (+23 bp a trade before costs, plain fade), thinner books, instants an hour off.
All 0.35, half 0.35, none 0.30 gives **P(HOLDS) = 0.46, P(ABSENT) = 0.27.** Written as 0.45 and 0.25.

## What each word changes
- **HOLDS:** three samples in a row. R530 becomes the first book of the strategy book, with its yield; its P(PASS) goes from 0.23 to about 0.5. Its frozen reading of spring 2027 still decides alone whether a stake is discussed.
- **ABSENT:** the effect belongs to the summer of 2026. R530 goes on as frozen, its P(PASS) falls to 0.1, and no sum of books counts it.
- **UNDECIDED:** nothing changes but the mean over all week-ends, given with its error.

## It failed because (written before)
1. The books of last winter were empty at the week-end and the last trades were hours old. The next-trade line shows it.
2. The outside price came back later than Sunday 20:00 in the winter, as on Lighter. Then the evening shows nothing, and the return would come on Monday morning: not tested here, a new page would be needed.
3. Two or three contracts a side: one company's news makes the week-end.
4. The clock: Monday 00:00 UTC in spring is the very minute outside prices return.

## Data
Hyperliquid's public `candleSnapshot`, 4 hours, `xyz:` contracts, fetched once by `python scripts/run_xyzwinter.py fetch` after the freeze, private copy in `data/xyz_4h` (git-ignored). Only dates, counts and numbers of trades of the winter were looked at before. The file of the design begins on 24 April 2026, so it holds the candles of the last week-end; no program computed it, and a second reader printed three of its bars. Nothing after 2026-09-28 is asked for. Then `python scripts/run_xyzwinter.py read`, once.
Trials: 1. Frozen inputs: `inputs.json`.
