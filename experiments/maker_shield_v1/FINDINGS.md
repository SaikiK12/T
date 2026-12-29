# FINDINGS: `maker_shield_v1` (SHIELD1). Kraken delays the takers by 20 milliseconds. Does the one who waits keep more?

**Closed on its pilot, 29 December 2026: no page, no round, nothing to stake.** After the switch, the average resting order on the covered contracts keeps about 0.3 bp and Kraken takes 2 from it; a robot whose cash is all counted earns nothing that can be told from luck.
**But the average is not every group:** on some contracts known beforehand the one who waits keeps 5 to 13 bp. A slow robot does not get it ([SHIELD2](results/group_robot.txt)).

| 10 to 30 September 2026, 24 September left out | Dollars a day | Seems to earn (half) | Kept after 1 minute | Kept after 5 minutes |
|---|---|---|---|---|
| First wave (37 contracts), before | 5.1 million | 11.6 bp | 1.0 | 0.1 |
| First wave, after | 10.5 million | 5.5 | 0.2 | 0.3 |
| The 129 others, before | 64.3 million | 11.1 | 1.1 | 0.7 |
| The 129 others, after | 99.0 million | 11.9 | 2.4 | 2.7 |
| Covered against others, all dollars together | | −6.9 | −2.1 | −1.7 |
| Covered against others, contract by contract (error) | | **−3.4 (1.0)** | +1.0 (0.7) | +1.75 (0.9) |

Averages weighted by dollars, 500 at most a trade, before the maker's fee of 2 bp. `python scripts/run_maker_shield.py pilot` ([output](results/pilot.txt)). The two last lines disagree in sign for what is kept: dollars moved towards contracts that keep little.

## What was written before any price was opened
- **What for (rule 24):** small books on Kraken print 30 to 50 million dollars a day in all; one order in a thousand at 1 bp net is 3 to 5 dollars a day on 2,000.
- **Mechanism, copied** ([guide](https://docs.kraken.com/exchange/guides/futures/maker-protection)): "a short, fixed delay applied to liquidity-taking order actions… It gives resting maker orders time to react to new information before an incoming aggressor can trade against them." 20 ms; cancellations are never held; five waves from 24 September to 17 December ([list](waves.csv)), the most liquid contracts never.
- **Who pays:** the fast takers who pick up late orders (R865). **What could spoil it:** professionals quote closer when they are picked off less, and the gain goes to the takers (Glosten and Milgrom).
- **Guess:** "the first wave's resting orders keep about 1 bp more after the switch than the others do, error about 1; the average resting order keeps about 2 bp before the fee, so nothing after it."
- **Stop:** "if the average resting order on covered contracts keeps under 2 bp (the maker's fee) in the pilot with nothing gained from the switch."
- Two more guesses, before the two programs below, are in [GUESS.md](GUESS.md).

## Reading
- **The switch's gain is not established.** By contract it goes from −0.1 to +1.5 (one minute) and from +1.2 to +2.3 (five) with three weights by dollars, to +6.5 and +9.9 with one vote a contract; a fake switch on 17 September moves by −1.0 and −0.6 with errors as large ([checks](results/check.txt)).
- **The nearer price** holds with the weights by dollars (−2.4 to −5.1), not with one vote a contract (+6.7, error 6.5).
- **Who leaves money:** the orders typed "Market" (+16 bp kept after five minutes, 21% of the dollars) and the liquidations (+29 to +55). The orders typed "IoC" take 3.5 (67%). The record gives the order's type, not who sends it. One cannot choose who comes.
- **Groups known beforehand stay above the fee** ([output](results/groups.txt)):
  - contracts that kept more than 4 bp before the 24th: 54, of which 13 covered; after it they keep **13.4** (error 2.2 by day, 5.7 by contract; 6.0 without the three largest). Inside the first two weeks: 8.2 (2.4), and 4.9 (1.3) the other way round;
  - the fifth of the contracts with most "Market" orders the day before: 3.9 before, 19.5 after (9.3 without the three largest).
  - Their price stands about 26 bp from the mark: who sells back as a taker gives most of it away. It takes a resting order both ways.
- **A one-sided robot sold back as a taker loses** ([replay](results/robot.txt)): 20 to 120 bp from the mark seen at the last trade before, 38 to 57 bp lost a dollar on the 30 deepest contracts, more on the first wave after its switch.
- **A two-sided robot with all its cash counted** ([replay](results/twoside.txt)), about 125 contracts, distance chosen on the seven days before: +23 dollars a day, **t 0.09**, worst day −2,225. The written bar was t 2. It closes here.

## What could make this wrong
- Three weeks, one switch, 37 contracts of which five make most of the dollars. September's end was busier than its middle.
- "Kept" is measured on the mark at the start of a minute, one to two (five to six) minutes after the trade.
- The one-sided robot sees an old mark on thin contracts (over 50 seconds for a tenth of the covered trades), and counts −5% when nobody trades for 15 minutes.
- The first version of this page said that every group was under the fee. A critic, who tried 4,782 groups, showed the ones above.
- Not looked at: the four later waves (1 October to 27 December stay unread), shares and metals, the rule since 29 October that lets resting orders in at once.

## What it leaves
- **SHIELD2, tried the same night on spent days, closed** ([pilot](results/group_robot.txt)): the two-sided robot on the contracts that had kept more than 4 bp in the seven days before (about 57, 500 dollars each) loses 300 to 2,400 dollars a day at 40 to 10 bp, and gains +144 at 120 bp with t 1.2 on 29,000 dollars. What the average order keeps there goes to orders faster or better placed than ours.
- **Taking on covered contracts seems to cost 2 to 5 bp less than it did** (weights by dollars). R510 charged 23 bp a side on Kraken, fees included, when most waves had already come. Nothing to change now.
- The lock on reserved contracts knows only full names (`PF_CROUSD`): with short names it lets everything through. `waves()` checks that it refuses one before it reads anything.
