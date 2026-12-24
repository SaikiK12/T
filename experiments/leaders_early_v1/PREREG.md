# R591 / M619 `leaders_early_v1`: did the day's leaders already keep leading after the New York open in 2017 to 2019?

Owner, 2026-12-24 15:11: « ce qui pourrait être le plus judicieux à faire en ce moment… des frais qui sont hyper bas. Et au final, qu'est-ce qui marcherait ». R300's rule is the lab's strongest idea killed
by fees, and R590 left one question open: habit of the most traded coins, or partly luck?

## What is known before this page
- **On the 50 most traded perpetuals, 2021 to September 2026 (read by R300):** +72.6 bp a day before costs (t 4.18), above zero every year; at Lighter's cost line +62.5. The rule is the best of 24 tried on 2021-2023.
- **2020, read blind (R392):** +120.2 before costs; missed its bar by a hair (p 0.0012 for 0.001).
- **Ranks 51 to 150, same years (R590):** +10.4 (t 0.91): not there.
- **The years before 2020: never read by this rule nor by any daily or intraday ranking of coins here.** Page search of 2026-12-24 ("2018-01", "2019 altcoin", "Binance spot"): only R573 (bitcoin and ether trends of one to eight weeks) and trend
  rules on a few long histories (R800's family) touch them.

**Why it is worth a read.** It is a second blind sample in time, on the most traded names, for the price of a free download. The paper lane needs until 2028 to say as much. It decides what comes next, not a stake.

## The rule: R300's, by R590's frozen code (`scripts/run_leaders.py`); only the prices change (`scripts/run_leaders_early.py`)
- **Data:** hourly bars of 188 Binance spot pairs quoted in bitcoin with a file from July 2017 to December 2019, dead ones included (`data/spot_btc_1h`, 3,727 monthly files of 191 pairs, 188 used, from the exchange's public archive, each checked against its sum). There were no
  perpetuals of small coins then. Quoted in bitcoin because few pairs were quoted in dollars; a book long and short the same amount gains the same in both, but for a second-order term. Bitcoin itself is not in the list, nor are three pairs that are no coin of their own (PAX and TUSD, which are dollars, and BTCB, a copy of bitcoin).
- **Day:** each day the NYSE is open. At 10:00 New York (last hourly close before it), names that traded in the last hour are ranked by their volume of the last 720 hours; the 50 first; those that also traded in the hour before 00:00 UTC; at least 30, or no book.
- **Book:** long the 3 that rose most since 00:00 UTC, short the 3 that fell most, equal weights, one unit a side; closed at the last traded close up to 24:00 UTC. No funding, no cost.
- **One thing added, chosen on counts only:** a name takes part when one price step (0.00000001 bitcoin) is at most 0.2% of its price at 10:00 New York; what its price does afterwards does not remove it. Otherwise 29% of the names picked would have moved by coarse steps (14% by steps above 1%): the "strongest of
  the day" would be a coin whose price clicked once. The book with every name is printed beside.
- 548 days have a book, from October 2017 (`results/counts.txt`).

## The answer: mean gain a day before costs, t with 5 lags, read once
- **HOLDS:** t ≥ 2.0 (one direction named in advance, one try). **REVERSED:** t ≤ −2.0. **ABSENT:** neither, and the top of the 95% range is under 36 bp, half the old gain. **UNDECIDED:** the rest.
- **And the odds:** how much likelier the figure is under a true gain of 36 to 72 bp (evenly spread) than under none. With K these odds, the chance of the rule goes from 0.45 before the read (0.55 before R590, my own figures) to 0.82 K / (1 + 0.82 K).
- Printed, no word: years, long and short legs, one hour later, every name, largest names, positions that moved by half or more.
- **What follows:** chance above 0.8 (K above 4.9): the next page builds the adaptive version (size by the distance between leaders and laggards, by each name's cost), judged on days not yet read. Under 0.25 (K below 0.41), **on this line and on the hour-later line both** (see 2 below): the card of the rule in the strategy book is marked "not there before 2020, chance under one in four" and nothing more is
  spent on it before its paper lane's date. Between: only the paper lane decides. No money in any case; spot coins could not be sold short then, so no yield is claimed.

**Power** (`results/power.txt`, weeks of the old days drawn at random; with a deviation 1.3 times larger in brackets): old gain, HOLDS 71% (49%); half of it, 23% (14%); nothing, 2%, ABSENT 27%, UNDECIDED 69%. The middle odds are 21 (6), 1.6 (1.3) and 0.16 (0.3): the odds say
more than the word.

**Checks before the freeze:** 20 faults planted one at a time in a copy of the program, all seen by the tests; a critic found six points on this page (repaired) and two in the program (repaired before the critic ended: a price falling under the step limit during the day, and dollars
ranked as coins).

## It failed because…
1. In 2017 to 2019 few Americans traded these coins at New York's opening; the habit, if there is one, may be younger. Then ABSENT says "not then", not "never".
2. Last trades on a spot book jump between the buyers' and the sellers' price: a leader's last trade is more often at the sellers' price, which lowers the gain that follows. The hour-later line has no such pull.
3. The boom of December 2017 and January 2018 decides alone: see the years and the ten best days.
4. 545 days are few: UNDECIDED is the likeliest word if the truth is half the old gain.

## Forecast, written after the list above and before the freeze
Chance 0.45 times the mean power of half and of the full gain (47%, 32% with the larger deviation), plus 2% when there is nothing: HOLDS 0.20, UNDECIDED 0.61, ABSENT 0.15, REVERSED 0.04; mean above zero 0.66; odds above 1 0.42.
