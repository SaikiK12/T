# R576 `rulebook_v1`: for each decision about a strategy, does the best published rule beat "change nothing"?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22. Code: `scripts/run_rulebook.py`, tests `tests/test_rulebook.py`. Method M601. The owner's request of 2026-12-22 23:09: the best measured rule
for each thing, "dynamique ou autre", with the names of the people who found it.

## 0. What is already known
- **Here.** Each decision was looked at once, on crypto, over months: refit every day or never (M600: +1.5 bp a day at a real fill, t 0.6), hold by regime (R233, null), shares between books (R228, R253, null; a Bayesian split,
  `docs/reviews/allocator_20261222.md`), stake and gate (`docs/GATES_ADDENDA.md`), thresholds (R565: a plain one does as well). Nobody here compared the rules on strategies whose later life is long enough to tell.
- **Searched** (`seen_rounds.py --pages`): `Chen,Zimmermann`, `OSAP`, `Open Source Asset Pricing`: no page. `factor,momentum,anomaly`, `anomalies,publication`, `volatility-managed`, `retire,strategy`, `stop-loss,rule`: notes of
  reading, no test on published stock strategies. The other agents' branches are in the search.
- **In the field** (papers read, or a summary where it says so; pages in the reader's report, to be copied in the FINDINGS). Tarun Gupta and Bryan Kelly 2019: a factor's month is followed by one like it (autocorrelation 0.11), timing each
  factor on its own past adds to holding all. Sina Ehsani and Juhani Linnainmaa 2022 (summary): factors earn after a winning year, little after a losing one. Scott Cederburg, Michael O'Doherty, Feifei Wang and Xuemin Yan 2020:
  holding less when volatility is high wins 53 times and loses 50 on 103 strategies. Kathryn Kaminski and Andrew Lo 2014 (summary): a stop loses on a random walk, can gain when returns trend. Amit Goyal and Sunil Wahal 2008 (summary):
  managers who were fired did as well after as those hired. Victor DeMiguel, Lorenzo Garlappi and Raman Uppal 2009 (summary): no optimiser beats equal shares every time. R. David McLean and Jeffrey Pontiff 2016: published
  strategies pay 58% less after publication.
- **What is not known:** the same rules, on the same strategies, all after publication, charged for their trades, in years after most of these papers.
- **Seen data.** Counts, dates, records before publication, and the precision of the measure before publication. After the rules were written, a scout of mine printed the mean return after publication of eleven of the 212 strategies in
  another build (value weighted; prices above 5 dollars): most near zero, momentum and earnings drift still paying. I read that table. No rule, constant or window has moved since. What moved, after a critic's reading and on made-up worlds only: how the
  pick is made, the order of the words, `trust` read on the same months for all (its two marks of age dropped), the error measure, and the reading on four regions. No comparison between a rule and holding has been seen.

## 1. Question, mechanism, worth
- **Question.** For somebody who runs published strategies: in the four decisions about one strategy (size, hold, stop, retire), does a rule that looks at the past beat never changing anything? In the two about many (share, trust), does a rule beat
  equal risk, or believing every backtest alike? A win of the last two says "a better way to share or to choose", not "adapting pays": they can win on lasting differences between strategies.
- **For a moving rule:** the mean of a strategy moves slowly (money enters and leaves over quarters), or some die at publication and others not. If a slow part has half-life H months and size tau against a monthly noise s, a share
  c = 1 - (sqrt(1 + 2L) - 1) / L of it can be known, L = H (tau / s)^2 / ln 2 (M600). With Gupta and Kelly's 0.11, tau / s = 0.33: at H = 12 months, L = 1.9 and c = 37%.
- **Against:** one year of a strategy with a yearly Sharpe of 0.4 has an error of 1. Most rules then trade noise, and pay for it.
- **Worth.** No payer is found here. The answer sets what the lab does with its own books when they win or lose, how it shares money, and the cut it gives a backtest. Assumed at most 0.3 bp a day on the stake; its larger value is the money not lost by a
  wrong habit.

## 2. Data
- **Open Source Asset Pricing**, Andrew Chen and Tom Zimmermann, release of October 2026: monthly long-short returns of 212 published predictors of American stock returns, to December 2025, with the year of each paper and its sample.
  Files and sha256 in `inputs.json`, checked at the start of the run. Before the costs inside each strategy.
- **Verdict on the build without small firms** (`no_micro`: firms above the 20th percentile of the New York exchange). Beside: as published (`original`), and weighted by size (`value_weighted`).
- **A strategy counts** from the January after its paper, if its paper's sample has 60 months and gained. 201 of 212; 7 are too short and 4 did not gain on larger firms.
- **Two windows of live months.** First: to December 2012 (154 strategies with at least 36 months, 19,572 strategy-months). Second: January 2013 to December 2025 (198; 30,015). Two strategies miss live months (95 and 3): their "12 months" are 12 months with a return.
- **Beside, four regions:** size, value, profit, investment and momentum in Europe, Japan, Asia-Pacific without Japan and the emerging markets (Kenneth French), called live from January 2000 to September 2026, those that gained before: 14.

## 3. The decisions and their rules
Everything at month t uses returns to the end of month t - 1. A change of size costs 0.20% per unit (0.10% on each leg, Gupta and Kelly's charge), entry included. Static: size 1 for ever.

| Decision | Rules (sources) |
|---|---|
| **size** | (usual volatility / volatility of the last 12 or 36 months), power 1 or 2, at most 2 (Alan Moreira and Tyler Muir 2017, from monthly returns: theirs uses days) |
| **hold** | on when the last 1, 3, 6, 12, 24, 36, 60, 120 months gained; long or short on the last 12 (Ehsani, Linnainmaa); past 1 or 12 months over volatility, between -2 and 2 (Gupta, Kelly); two speeds, 12 and 2 months, mixed by their own past (Christian Goulding, Campbell Harvey, Michele Mazzoleni 2024); mean with a half-life of 24 or 60 months over the paper's; a regression on all strategies refitted each January |
| **stop** | out when 12 months lost more than one yearly volatility, back when 3 gained; out 6 months after a fall of 1.5; size falling to zero at a fall of 3 (Sanford Grossman, Zhongquan Zhou 1993); out one month after a month worse than two deviations |
| **retire** | for good: 36 or 60 months lost; live record with t under -1; fall beyond (1.645 s)^2 / (4 m) (David Bailey, Marcos López de Prado 2015); Page's alarm at 8 |
| **share** | against equal risk, from 1990: by the paper's t; best half of the last month or year; mean of 60 months; the same drawn to the common mean (Charles Stein's shrinkage); least variance and mean-variance (Olivier Ledoit, Michael Wolf 2004); exponential weights with a memory of 100 months; the regression above. Equal risk itself is re-measured each month (volatility of 60 months, new strategies) |
| **trust** | keep the best third by: t, Sharpe, last 60 months of the sample, the whole record to publication, the months between sample and publication; or only accounting, only price |

The constants of `stop` and of Page's alarm are mine, set before any reading. Where ours depart from the papers: monthly data everywhere; "usual volatility" is the median of the paper's sample; Gupta and Kelly's sizes are not made to sum to one long, one short;
least variance and mean-variance are solved, then cut at zero; the exponential weights learn at 0.1; the regression starts with 1,000 rows, so it changes nothing before about 2007 in the four regions.

## 4. Measure and words
- **Gain of a rule:** mean over strategies of (yearly Sharpe under the rule minus yearly Sharpe held for ever); cash counts as zero. For `share`: Sharpe of the shared book minus the equal-risk one. For `trust`: what those kept earned above all strategies
  live in the same months, in units of their own volatility, a year, so that a good decade gives no credit.
- **Error:** 2,000 redraws of the months in blocks of 12 on average, the same months for all strategies; half the width of the middle 68% of the draws; read with Student's law, one degree of freedom less than the years of the window (12 in the second).
- **One pick, one read.** In each decision the rule with the largest gain in the first window is read once in the second. When no rule gained in the first window, nothing is read: **NO RULE.** Six reads, Holm at 5% one-sided. (On made-up worlds the largest
  gain did as well as the best t, or better, in every decision; section 5.)
- **STATIC STAYS:** a gain of 0.05 or more is ruled out at 5%. **RULE WINS:** else, and the gain passes Holm. **OPEN:** neither.
- **A word speaks of the picked rule only.** The page writes its name, and the share of months in which it changed something (more than 5% of the size) beside the word.

## 5. Power
- **Precision, on the months before publication** (months the test never reads; 119 strategies in 1977-1989, 110 from 1990 to publication). Standard error of the gain in yearly Sharpe, and the smallest gain seen 4 times in 5 at the second error, at the first and at the last
  step of Holm (3.65 and 2.66 errors):

| Decision | Error, 1977-1989 | Error, 1990 to publication | Smallest gain seen, first step | last step |
|---|---|---|---|---|
| size | 0.013 to 0.027 | 0.017 to 0.034 | 0.06 to 0.12 | 0.05 to 0.09 |
| hold, slow rules (12 to 60 months) | 0.047 to 0.075 | 0.027 to 0.043 | 0.10 to 0.16 | 0.07 to 0.11 |
| hold, fast or two-sided | 0.053 to 0.141 | 0.050 to 0.094 | 0.18 to 0.34 | 0.13 to 0.25 |
| stop | 0.009 to 0.036 | 0.009 to 0.029 | 0.03 to 0.11 | 0.02 to 0.08 |
| retire | 0.058 to 0.113 | 0.036 to 0.054 | 0.13 to 0.20 | 0.10 to 0.14 |
| share | 0.14 to 0.51 | 0.08 to 0.19 | 0.28 to 0.71 | 0.20 to 0.52 |
| trust | 0.044 to 0.084 | 0.032 to 0.058 | 0.12 to 0.21 | 0.09 to 0.15 |

- **Made-up worlds,** 200 strategies, the runner's own code and words. Two choices were settled on them: the rule picked is the one with the largest gain (it did as well as the best t, or as a gain drawn to zero by its error); Student's law replaces the normal one
  (where all strategies are alike, one mark of `trust` passed the strict limit 2.1% of the time instead of 0.8%; 1.3% now).

| World | Reads | What the words said |
|---|---|---|
| nothing to find (40) | 240 | no RULE WINS, 24 OPEN, 60 STATIC STAYS, 156 NO RULE |
| a slow part of the size Gupta and Kelly measured (20) | 120 | `hold` wins 19 times in 20, `stop` 20; `retire` never |
| a slow part of 0.20: a month follows the last by 0.04 (30) | 180 | `hold` and `stop` never win: after their trades the best adds less than 0.01 |
| pay halved at publication (20), a third dead at publication (16) | 216 | `hold`, `stop`, `retire`: NO RULE each time; `trust` wins 11 of 20 and 15 of 16, `share` 14 and 15 |

- **So,** before reading: `hold` can win only if the momentum of strategies is near its published size; `retire` cannot win when the dead pay zero; `share` wins easily when strategies keep the same sources for good.

## 6. Read beside it, deciding nothing
- The picked rule in 2013-2019 and 2020-2025: some papers above (2017, 2019, 2022, 2024) saw years of the second window. **If a RULE WINS has a gain of zero or less in 2020-2025, the page says "may be the papers' own years".** Also the smallest gain when one calendar year is left out.
- The three builds; no charge, a charge of 0.50%, a charge of 0.20% a month for holding (where retiring has something to save). **When a word changes in one of them, the page says so.**
- Four regions, for all decisions but `trust`: **if the picked rule's gain there has t under -1, the page says "holds on American strategies only".**
- What a paper's Sharpe becomes: live mean over sample mean, by period. It is the cut to give a backtest.
- All rules in both windows, printed. None other than the pick may be called a finding: it would be a hypothesis for fresh data.

## 7. It failed because (written before)
1. The second window is one regime: value died and came back, momentum crashed twice. Thirteen years are few for slow rules. Hence OPEN as a word, and the regions.
2. Most live strategies pay about nothing: the difference between rules then measures noise plus costs, and "static" wins by paying no fee. The table says how often each rule is out.
3. Strategies are cousins (201 names, perhaps twenty sources). The redraw keeps months together, so the error counts it; the number of names does not add proof.
4. The pick rests on 1974-2012, with few strategies before 1995. A wrong pick is possible; the full table shows it.
5. Retiring cannot win when the dead pay zero: being in a dead strategy costs nothing in this measure. Hence the reading with a holding charge.
6. These are stock strategies, months, no leverage. Transfer to a funding carry is a guess: M600 already says that a carry learns from the payment, not from its gain.

## 8. Forecasts (`registry/forecasts.csv`), probability of RULE WINS
Base rate here for a rule across stocks 14%, for a rule on portfolios 0 of 8. Above it only where one fact lifts it: `hold` (Gupta and Kelly's 65 factors), `share` (lasting sources: every world above), `trust` (Falck, Rej and Thesmar: a better record before is a better one after).

| size | hold | stop | retire | share | trust |
|---|---|---|---|---|---|
| 0.05 | 0.25 | 0.10 | 0.05 | 0.25 | 0.30 |

And: the live mean of all strategies is between 0.30 and 0.60 of the sample mean, all years, without small firms: 0.50.

## 9. What each answer changes
- **RULE WINS:** its line enters `docs/methods/decision_rules.md` as measured, and the lab's own books are read with it beside the static one, from their next dated look on. No stake moves by it.
- **STATIC STAYS, NO RULE:** the line says "change nothing" and names the rule that was ruled out, with the largest gain it could still have; the other rules of that decision are not ruled out, and the table shows them. The lab proposes none of them for its own books without fresh data.
- **OPEN:** the line says "not decided" and what gain could still hide. Static is then the default, not a finding.
- **Retire:** read with the charge for holding beside it, for a dead strategy that costs nothing gives a leaver nothing to save.
- Money: none follows from this round.
