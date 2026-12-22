# R567 parting_v1: two venues part in a crash and stay parted. Does closing the gap pay, on 659 coins never read for it?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22. Register row CB2, method M578. One trial.

## 1. The question
When the perps of one coin part by 5% between Binance and Gate, and the gap is still 2% an hour later and at the minute
of the order, does buying the cheap one and selling the dear one pay after costs and funding?

## 2. What the lab already knows
- CB1 (2026-12-22): at 100 bp, entered an hour late, it loses 44 bp a trade at 2x costs (2,234 trades). The gap has gone.
- CB2, on the 203 coins of R565's list, 2021 to September 2026: at 500 bp and still 200 bp an hour later, 73 trades made
  +248 bp at 3x costs. **That number left two things out:** funding, and an exit when one contract stops trading.
- With both (this runner, `dev`): 66 trades make −102 bp, because of LUNA (−12,256) and of funding (−112 on average). On
  RIVER, RESOLV or OMG the gap is not an error: one venue settles −2% an hour or every four hours, and the price already
  holds the payments to come.
- **With calm funding on both venues (rule below): 31 trades on 14 days, +313 bp a day of trades at 3x (t 2.8), 84% of
  trades above 0, worst −590** (`dev.txt`). At the worst price of each minute and 1x costs: +257, t 2.0, not significant.
  Thirteen of the 14 days are in 2021, the other is 10 October 2025 with 12 of the 31 trades. The filter was chosen after
  seeing those trades. This is why the test below uses other coins.
- Outside the lab's own runs: the model's read quoted in CB1 and E041 (`docs/reviews/enhancements_100_all_axes_20261207.md`)
  saw many coins' gaps on 9 and 10 October 2025, some of these 659 among them. The result without that day is reported.
  R525 read the daily funding and closes of these coins, never their hours.

## 3. The mechanism
- **Who pays (assumed):** holders whose positions one venue's engine closes at any price, while the capital that would
  buy there is stuck: transfers, margin already used, risk limits. The gap closes when that capital arrives: median 3
  hours in development.
- **Barrier:** money must already sit on both venues. Fast desks take the first minutes; this rule comes an hour later.
- **Who loses:** the gap that announces a halt (LUNA, ANC), and the gap that is only funding to come.
- **Size (Fermi, from development):** 5.4 trades a year on 203 coins, on 2.4 days. A book of five places made 0.43
  bp a day of capital at 3x costs (0.09 € on 2,000 €): an overlay on money that already waits on two venues, not a strategy alone.

## 4. The rule (`scripts/run_parting.py`; signal in `measure_crash_basis.py`, events in `measure_crash_fill.py`)
- **Coins:** the 659 of R525's table with a Binance and a Gate perp that are not in R565's list. Hours 2021-01-01 to
  2026-09-30. No hour of theirs was read before the freeze: only counts of files and rows. They have a Binance perp, so
  they are not in Gate's reserved sample (`docs/GATES.md`); the build had put them there because the hourly archive lacked
  them, and they were moved to `open/` on 2026-12-22 (their 2020 rows stay reserved).
- **Signal,** close of hour t: |log(Binance / Gate) − its median of the 168 hours before| ≥ 500 bp; both traded in the hour;
  Binance traded 1 million dollars or more; Gate's volume at or above its own 168-hour median; the usual |gap| under 125 bp.
- **Same contract:** the usual log ratio is within 5% of a power of ten, else the event is dropped. So is a gap of a factor
  of two or more at the decision: that is a migration or a unit change, not a parting. An event whose 24-hour exit window
  would end after 30 September 2026 is not taken.
- **Decision,** close of hour t + 1: same sign, gap still 200 bp or more, both traded in that hour.
- **Calm funding:** the last rate settled on each venue is at most 30 bp per 8 hours in size. No record: no trade.
- **Order:** the first minute, 5 to 30 minutes after that close, in which both venues trade and the gap is 200 bp or
  more. **Fill:** both legs at the close of the next minute in which both trade, at most 30 minutes after that one.
- **Exit:** decided at the close of the hour after the first hour whose |gap| is at most 20 bp, or after 24 hours; filled at
  the close of the first minute in which both trade, 5 minutes to 24 hours later. If both trade but never in the same
  minute, each leg takes its own first print 5 minutes later or more.
- **Halt:** one venue has no trade at all in the 24 hours after the exit hour (hourly bars). The trade then takes the worse
  of two prices: the last common minute, or each leg at its own last print 30 minutes after the planned exit.
- **Hole:** the minute files are empty where the hourly bar shows trades. No trade, counted. **Unit change** inside the hold
  (the exit gap within 5% of a power of ten other than one): no trade, counted.
- Equal notional, fixed quantities. One signal a coin until its gap has closed or 24 hours have passed, whether or not an
  order was sent.
- **Costs:** 84 bp a round trip of both legs (3x of 7 bp a leg-side), since books are thin then. Funding settled between
  the fills is added.

## 5. The test
- **Unit: a UTC day.** Each day with trades counts once, by the mean net of its trades (3x costs, funding in). t = mean /
  (standard deviation / √days), Student with days − 1 degrees of freedom.
- **PASS** needs all of: t at or above the 97.5% point; the mean at or above 100 bp; the mean without the best day above 0;
  the mean at the worst price of each minute (buy at the high, sell at the low) and 1x costs at or above 100 bp; the mean
  above 0 when each halted trade is charged a further 5,000 bp.
  **HARM:** t at or below minus the 97.5% point. **NULL** otherwise. **INCOMPLETE** under 10 days, or when holes are more
  than 10% of the orders.
- One run: `results/attempt.txt` is written once every trade is priced and before anything is shown. A download that fails
  before that leaves no result and may be started again.
- Reported, no decision: means by trade at 1x, 2x, 3x; price without funding; t at the worst prices; years; without 2025-10-10; one trade a coin; legs that lose 45% or 90%; dollars traded in
  the fill minute; a book of five places.

## 6. Power and forecasts (`dev.txt`)
Days of the development trades drawn at random, the same decision code, their mean shifted.

| True mean | 10 days | 14 days | 20 days | 40 days |
|---|---|---|---|---|
| 313 (seen) | 0.58 | 0.73 | 0.87 | 0.98 |
| 203 (one standard error under) | 0.31 | 0.40 | 0.50 | 0.73 |
| 156 (half) | 0.22 | 0.25 | 0.35 | 0.46 |
| 0 | 0.03 | 0.03 | 0.02 | 0.01 |

HARM at zero: about 0.02. **Blind zones:** the draw contains no halted trade, so it says nothing of a sample with halts; and
13 of the 14 seen days are in 2021, when only 63 of the fresh coins existed.
- Days expected: the 60 development coins that existed before July 2021 gave 13 days that year; 63 fresh coins existed then,
  smaller ones, and some days since. 10 days or more: 0.70 (my judgment).
- F532: PASS, 0.20 = 0.70 × [0.6 × 0.45 + 0.4 × 0.03]. The micro family passes 11%; the lift comes from the same rule on
  203 other coins.
- F533: mean at 3x above 0, given 10 days or more, 0.72.

## 7. It failed because... (written before)
1. Fewer than ten days: outside 2021 and 10 October 2025, calm-funding partings hardly exist.
2. The small coins' partings are one venue's stale or broken contract, and the fills are not real.
3. New listings part because of a different index, a different multiplier or a migration, not because of a crash.
4. The gap closes in minutes on recent coins, so the order is never sent.
5. The filter was fitted to 66 trades.

A critic read this protocol before the freeze (2026-12-22): four blocking points (the fill price decided the verdict, a
halted leg was kept at its last common price, the run could be spent by a failed download, a unit change counted as a
profit) and seven others. All are in the rule above.

## 8. What a PASS buys
A rule to write for the pairs a client in France can open (Kraken, Hyperliquid, One Trading, Bitstamp), and a forward
record. No stake. Neither Binance's nor Gate's perps are open to France.
