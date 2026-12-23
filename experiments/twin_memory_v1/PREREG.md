# R583 `twin_memory_v1`: the same rule with a habit that never forgets, on years nobody had opened

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-23, after the first look of [R582](../twin_brazil_v1/PREREG.md) and before any file of 2020 to 2026 was opened. Code `scripts/run_twin_memory.py` (the habit, the mark, the read); everything else is `scripts/run_twin_brazil.py`, frozen the same day. Tests `tests/test_twin_memory.py`.
Method M611, register row TWIN3, dossier [twin_prices.md](../../docs/methods/twin_prices.md). The owner's question behind it: the best measured rule for each thing, "que soit dynamique ou autre": **how fast should a rule that learns forget?**
**Read before R582's last look,** which reads the same years and prints beside its own number the rule tested here, on all years together.

## 0. What is already known
- **R582, first look (1995-2002 and 2008-2019), read once 2026-12-23:** the rule whose habit follows the last 125, 250 and 500 closes made +1.80 bp a day of a whole place out (error 0.95), UNDECIDED. Beside it, written before the read as something that decides nothing, the same rule with a habit equal to the mean of all the past: **+2.95 (0.74)**. This test was chosen because of that line.
- **Looked at afterwards, on those same years** (`results/seen.txt`, by `scripts/twin_brazil_posthoc.py`). From 125 closes on, the longer the memory the better: 60 closes +1.31 (1.48), 125 +1.22 (1.20), 250 +1.39 (0.92), 500 +2.34 (0.76), 1,000 +2.32 (0.67), 1,500 +2.73 (0.69), 2,500 +2.90 (0.71), all the past +2.95 (0.74).
  By period, all the past against R582's: 1995-2002 +2.42 (1.90) and +0.70 (2.34); 2003-2007 (learning years, here with the closes since 1994 behind them; R582's own print starts in 2003 and says +3.01 (2.74)) +3.09 (1.75) and +2.04 (2.09); 2008-2012 +3.35 (0.97) and +1.75 (0.78); 2013-2019 +3.03 (1.01) and +2.72 (1.43).
  Paired by quarter, the difference on the first look is +1.16 (0.73): not proven.
- **Where it comes from: fewer costs, not better calls.** Net a day = what the gap gives back a day, less the cost of a call spread over the days it lasts. Before costs the two habits make the same, +4.18 and +4.24. A call costs the same, 131 and 130 bp, but lasts 107 place-days instead of 53: a habit that learns walks towards the price and closes the call sooner, with half as much gained before costs (about 225 bp against 447).
- **On the owner's 56 pairs, the other way round** (years read by R581, middle quotes): since 2020, all the past +1.81 (0.96) in 29 calls, R582's habit +5.38 (1.96) in 38; 2010-2019, +1.12 (0.81) and +4.47 (2.09). There the long memory makes calls that give back a third as much a day before costs (+2.27 against +6.98), and a place stays out nearly three times as long, for a sum of gains no larger:
  since 2020, 12,800 bp of a place against 14,000; before, 3,000 against 4,600. On the 25 ordinary European pairs since 2020: 2 calls, +0.59 (1.16), against 6 calls, +10.74 (4.90); none before.
- **How far gaps travel** (mean squared move): from 20 to 1,000 closes, 7.8 times farther in Brazil and 7.7 on the owner's pairs; a price that wanders freely, 50 times. Fitted as a part that stays for good (variance P a day), a part that comes back (variance X, mean life T) and the noise of the quotes (E), a habit over N closes is wrong by **P·N/3 + (2·T·X + E)/N**, least at **N = √(3·(2·T·X + E)/P)**.
  In Brazil 55% of the travel over 1,000 closes never comes back (70% on 1995-2006, 6% on 2007-2019), and the least error is at 450 closes, 200 to 570 when the lines are drawn again, 285 on 1995-2006, 2,350 on 2007-2019. **So the formula does not ask for a habit of all the past: it points near R582's own windows, without pinning them down.**
- **Never opened by anyone here:** the files of 2020 to 2026, fetched 2026-12-23 for R582's last look, one every few minutes. The code writes them to disk and prints nothing of what they hold but their size; their fingerprints are taken at the freeze (`inputs.json`).
- **The lab before:** no page on share classes before 2026-12-23 (`seen_rounds.py --pages` on "share classes", "dual class", "preference shares": R581, R582 and one reading note). Family of rules that compare shares: 3 of 21 decided tests passed, 14%.

## 1. Question and rule
- **Question.** On 2020-01-02 to 2026-09-30, does the owner of the most traded share gain, after the closing bid and ask, with R582's rule whose habit is the mean of all the closes since 1994 (or since the first day of the pair)?
- **Rule:** that of R582, sections 2 and 3, to the letter: which lines, in at 800 bp under the habit when half of it pays, the part 300 / swing, out at zero, costs. **One thing changes:** habit = mean of all the medians of five closes since the first one.

## 2. Measure and words
- **The number:** net gain in bp a day of a whole place out, all calls; error by quarters (27).
- **PAYS:** above zero by 2.10 errors, with every day and without the days a right goes off. **DOES NOT PAY:** +1 bp a day excluded by the same margin, twice too. **UNDECIDED:** neither.
- **Why 2.10:** in worlds where nothing comes back, moved to a net gain of zero (`results/worlds.txt`: 300 with one draw for all lines, 300 with one draw a line, 27 quarters of 2013-2019 each), 2.10 lets 2.7% and 2.0% of them through. R582's two looks let 4 to 5% through and its last one reads the same years: up to 7% that one of the two says PAYS on nothing.
- **Quarters as pieces, though a place is held a year:** on the years seen, the quarters' residuals are not linked (-0.06 one apart, +0.20 two apart), and the error with whole years as pieces is 0.84 instead of 0.74. In 150 worlds where nothing comes back the error given is 1.01 for a true spread of 0.89.
- **Beside it, no word:** R582's habit on the same years and the paired difference; all that R582 reads beside its own number.

## 3. Power
The error was 1.0 on 2013-2019 (28 quarters) and 1.9 on 1995-2002 (32). With 1.2, a true +3 PAYS two times in three, +2 one time in three, +1 one in ten; with 1.9, three in ten, one in seven, one in seventeen. A rule worth nothing reads UNDECIDED nine times in ten. The two habits cannot be told apart by this read: their difference had an error of 1.2 on 2013-2019.

## 4. It failed because (written before)
1. Fewer lines: I expect fewer Brazilian companies with two classes in these years (not checked), so a larger error.
2. The memory was chosen on the years that praised it: +2.95 is the best end of a smooth curve.
3. A gap that moved for good (a merger announced, a class about to disappear) is held for years by a habit that never forgets: perhaps what happened on the owner's pairs (not checked).
4. 2020: quotes too wide to act on just when gaps were at their widest.

## 5. Forecasts (`registry/forecasts.csv`)
- **F656:** the read PAYS: 0.32, against 14% for the family. What lifts it: a rule written before the first look, t 4 there, the same sign in four periods. True gain near +2.0, give or take 0.9, after taking a third off what was seen; error near 1.2; the word must stand twice.
- **F657:** on the same years the habit that never forgets nets more than R582's: 0.65.

## 6. What each answer changes
- **PAYS,** with the rule less the average rare class above zero before costs, and five places above zero: the rule goes on paper on the owner's 56 pairs, **with the two habits side by side** since they rank the other way round there, read once a day at Lang & Schwarz's bids and asks. No stake before paper proves it.
- **Anything else:** no paper for it.
- **The rulebook's line on how fast to forget** changes on this read only if the paired difference with R582's habit is more than 2.10 errors from zero, which is unlikely (section 3). Otherwise it keeps the measured split, what a call gives back a day less its cost over the days it lasts, as a way to look, not as a rule.
