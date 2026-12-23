# R580 `world_rules_v1`: which backtest to believe, read outside America

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-23. Code: `scripts/run_world_rules.py` (it imports `scripts/run_rulebook.py`, frozen by R576), tests `tests/test_world_rules.py`. Method M607. Register row WORLD1.
The owner's request of 2026-12-22 23:09: the best measured rule for each thing.

## 0. What is already known
- **Here (R576, `experiments/rulebook_v1/FINDINGS.md`):** 44 published rules on 201 American stock strategies after publication; the pick on the months to 2012, one read on 2013-2025. Two answers stayed OPEN: sharing the money with mean-variance on shrunk inputs instead of equal
  risk (+0.12 of yearly Sharpe, error 0.20) and believing the third of the strategies with the highest t in the paper's sample (+0.08, error 0.05).
- **These two are read again because they came out above zero.** That is a choice made on American noise, and regions share part of it. The fresh part of section 4 reduces what that choice brings.
- **Searched** (`seen_rounds.py --pages`, 2026-12-23): `Jensen,Kelly,Pedersen`: `open_questions.md` (the row of this test) and `PRIMARY_EQUATIONS.md` (another paper); `JKP`, `Jacobs,Müller`: nothing; `international,anomalies`: `SOURCES.md`, a list; `cross-market,confirmation`: two pages
  on crypto venues. Nobody here has asked what a record in other markets is worth.
- **In the field.** Theis Jensen, Bryan Kelly, Lasse Pedersen, 2023, "Is There a Replication Crisis in Finance?" (read: pages 6, 27 to 33): in America the monthly alpha falls from 0.49% in the paper's sample to 0.26% after it; across factors the later alpha is 0.26 times the earlier one
  after the sample and 0.57 times before it (t 3.5 to 5.3); alphas abroad line up with the American ones over the whole period. Heiko Jacobs, Sebastian Müller, 2020, "Anomalies across the globe" (slides read): 241 anomalies in 39 markets, only America shows a reliable fall after
  publication. R. David McLean, Jeffrey Pontiff 2016 (R576). Antoine Falck, Adam Rej, David Thesmar 2021: American and older records, `decision_rules.md` row 11.
- **On the error.** Colin Cameron, Jonah Gelbach, Douglas Miller, 2011, "Robust Inference With Multiway Clustering"; Samuel Thompson, 2011, "Simple formulas for standard errors that cluster by both firm and time": when a number averages things that share two kinds of luck (the same months, the
  same family), the variance is the one of the first kind plus the one of the second less what both count.
- **What is not known:** whether a record in other markets, seen before the paper, sorts the later gains; whether the American t sorts them in markets the paper did not look at; what is left of a factor outside America since 2013, by theme.
- **Seen data.** Of this file only places, names, dates and counts of stocks (the column of returns is never loaded by `count` and `worlds`). Fourteen regional factors of Kenneth French (size, value, profit, investment, momentum, 2000 to 2026-09) were read by R576; their correlation between
  regions, 0.34, is used in section 5. What the two papers print.
- **A critic read a first version (2026-12-23)** and found four faults, all repaired here before any return was opened: the fresh part grew when America lost; the error covered other months, not other strategies; the record abroad was cut at the start of the paper's sample; no
  `inputs.json`. The error is now two-way, the measure a slope on all ranks, and the two reads stand in a fixed order. The same critic read this version: nothing that forbids the freeze, six small points applied (one in the code: home and abroad always show the same themes, no number moved).

## 1. Question, mechanism, worth
- **`abroad`, first:** do the factors with the best record in the *other* foreign regions, before the paper, earn more after it? This is the lab's own habit: we believe a rule more when it also works in another market. Never measured, not picked on any result.
- **`trust`, second:** do the factors with the highest American t, over the paper's own sample, earn more than the others outside America after publication? For: a high t is partly a high true mean, and a mean due to risk or habit is the same everywhere. Against: the highest t are partly
  luck and are copied first.
- **`share`** (mean-variance on shrunk inputs against equal risk, inside each region) **is printed and gets no word:** section 5 shows that six regions and thirteen years cannot tell a lead under about 0.55 from nothing, and America gave 0.12.
- **Worth.** No payer is found here. The answer orders the lab's candidates and says whether a confirmation in another market is worth its hours. Assumed at most 0.1 to 0.3 bp a day on the stake.
- **Why now, against what** (P x value / hours, all assumed): this one 0.30 x 0.04 €/day / 1 h left to do; year-end tax selling of losers (TAX1) 0.10 x 0.15 / 2; property funds sold at half their value (SCPI1) 0.10 x 0.2 / 15; companies that hold coins and announce their
  liquidation 0.15 x 0.15 / 4. The data are here and the code is R576's.

## 2. Data
- **Global Factor Data** (jkpfactors.com, downloaded 2026-12-23): monthly long-short returns of 153 factors by country, capped weights, to December 2025, signed as in the papers; the authors' table of papers and samples; their thirteen themes. Three files, in `inputs.json`, checked at the start.
- **A factor counts** if the table names a paper and its sample (142 of 153), if its American sample has 60 months, and if it gained there. It goes live in the January after the paper.
- **Regions, apart from each other:** Europe (15 developed countries), Japan, Asia-Pacific (Australia, Hong Kong, Singapore, New Zealand), Canada, emerging Asia (8), other emerging (20 names in the code). Inside a region, countries are weighted by the number of stocks the factor holds
  (the file has no market value). The authors' floors: 5 stocks on each side, 3 countries in a region (Japan and Canada are one).
- **How many:** 142 factors have a paper. In a made-up world of the same shape 128 pass the filters and live in each region in 2013-2025, 115 to 120 of them with a record elsewhere of 60 months; 94 to 96 live in 1990-2012. The real numbers are printed with the read.

## 3. The reads
Everything at month t uses returns to the end of month t - 1.

| Read | The mark | Against |
|---|---|---|
| `abroad` | t of the mean of the *other* foreign regions, each in units of its own volatility, over every month they have to the December of the paper's year (12 at least in a region, 60 in all) | the live factors of the region that have such a record |
| `trust` | American t in the paper's own sample | all live factors of the region |
| `share`, beside | weights = positive part of (shrunk covariance)^-1 x shrunk means, on the last 120 months, factors sized by their last 60; 0.20% per unit changed | equal risk, same charge |

`trust` and `share` are R576's picks with its settings, from its own functions; abroad, `share` also sees the months before the paper's sample, which R576 did not have. A region's book starts with nine live factors known for 48 of the last 60 months. One factor (`div12m_me`, paper of 1979,
sample to 1980) has a year of its American mark that counts as live; it is outside both windows read here.

## 4. Measure and words
- **Gain, yearly Sharpe.** Each factor against the others live in the same months, in units of its own volatility. The gain is the slope of these means on the normal scores of the mark's ranks, in the unit where the best third stands 1 above the mean of all: it reads as "what the best third earns
  above all", and it uses every rank, so its noise is lower (6 to 9% for `abroad`, 17% for `trust`, on worlds with nothing to find). The best third itself is printed beside. For `share`: Sharpe of the shared book less that of equal risk.
- **The number read is the mean of the six regions, 2013-2025.**
- **Error, two ways.** Months: 2,000 redraws in blocks of 12 on average, the same months for all regions, times 1.2 (the bare error is short by that much on made-up worlds). Themes: the parts of the slope that each of the thirteen themes brings, summed over regions, squared and
  added, times k/(k - 1), less what the months already explain of them; never below zero. The two are added. Student's law with 12 degrees of freedom. `share`: months only, times 1.8.
- **Fresh part**, for `trust`: gain abroad less b x the American gain of the same months in the same file; b = covariance over variance, both two-way, floored at zero; nothing is taken out when America lost, so the fresh part is never above the gain. It reduces what R576's choice brings; it
  does not remove it all. If the rule is good everywhere the fresh part is under the truth.
- **A fixed order, each at 5%, one-sided:** `abroad` first; `trust` can win only if `abroad` has. One false win in twenty is the most the two can give together, and the first keeps its full power.
- **RULE WINS:** the gain of `abroad`, the fresh part of `trust`, passes in its turn. **STATIC STAYS:** else, and a gain of 0.05 or more is ruled out at 5%. **OPEN:** neither.
- **A second OPEN closes the question** for stock factors: the default stays (all alike) and the lab spends no third look on it. That holds also when `trust` passes alone and stays OPEN only because `abroad` did not win: it is then reported in those words, and closed, because no unread
  data of this kind remain but the years to come. For `share` the question closes here whatever is printed: equal risk stays, because no data of this kind can settle it.

## 5. False alarms and power
Made-up worlds in the shape of the real file (its presence month by month, its papers, its themes), judged by the runner's own code. Ten shared sources as uneven as among R576's American strategies (the first two carry 40% of the variance), 0.34 of the variance common to all regions, the
factors of a theme alike in their loads and their record. Yearly Sharpe 0.30 before the paper, spread 0.25; after it 0.15, plus a kept part of the factor's distance to the others, plus a spread `other` that no record announces. Measured on R576's data, that later spread is 0.03 (1990-2012)
and 0.13 (2013-2025).

| Kept | `other` | Worlds | True gain | `abroad`: WINS / STAYS | `trust`: WINS / STAYS | `trust` alone at 5% |
|---|---|---|---|---|---|---|
| nothing | 0 | 300 | 0.00 | 3.3% / 38% | 0.3% / 45% | 1.7% |
| nothing | 0.125 | 300 | 0.00 | 2.3% / 33% | 0.7% / 37% | 2.0% |
| nothing | 0.25 | 300 | 0.00 | 4.3% / 24% | 0.3% / 34% | 2.3% |
| a quarter | 0.125 | 200 | 0.04 | 26% / 5% | 9% / 7% | 16% |
| a half | 0.125 | 200 | 0.08 | 66% / 0% | 28% / 0.5% | 42% |
| all | 0.125 | 200 | 0.17 | 93% / 0% | 75% / 0% | 80% |

- **False wins: 2.3 to 4.3% of the worlds**, 5% wanted. The spread of the gains over worlds is 0.88 to 0.98 of the error given: the test is a little severe.
- **Blind zone.** A true gain of 0.04 is seen one time in four; under 0.08 the likely word is OPEN. `trust` has no even chance at any gain we expect: its number is worth more than its word.
- **Chosen on these worlds, not on returns:** the slope instead of the best third (66% against 59%), the fixed order instead of Holm (66% against 54%), the 1.2.
- **`share`:** on one world with its noise redrawn 77 times its gains spread 1.8 times wider than the bare error, whose months cannot tell how the weights follow the noise they are fitted on: an error near 0.25, so a lead under 0.55 is not seen. R576's errors were short the same way: 0.20 for
  `share` is about 0.36, and 0.05 for `trust` covered months only. Both its OPEN stand.

## 6. Read beside it, deciding nothing
- The best third itself; `share`; the same reads to 2012, in 2013-2019 and in 2020-2025; without a charge and at 0.50%; each region; without the worst-case year; **without each theme in turn, the others ranked again**; how many factors of each theme sit in the best third.
- **What is left abroad:** mean live Sharpe over the American one in the paper's sample, by region and period, and the straight line between the two.
- **Themes abroad** (the authors' thirteen): mean yearly Sharpe of their factors, to 2012 and since 2013. It feeds a question about funds (does a factor fund add to a plain world fund in a PEA?), which would need its own test on fund prices.

## 7. It failed because (written before)
1. Factors are cousins: thirteen come from one paper on accruals. The best third may be one theme, and its fate is one draw. The error now counts themes; the count by theme and the read without each theme are printed.
2. The authors drew up this list of 153 in 2021-2023, knowing part of 2013-2025. It flatters the level of all factors ("what is left", the third forecast), less the order among them.
3. The American t of this file is not the paper's: other weights, other filters.
4. Thirteen years, one regime: value died and came back.
5. Small regions hold few stocks: their factors are noisy, which pulls every gain towards zero.
6. 2013-2025 abroad is not independent of what R576 read; the fresh part corrects for the mean of that link, not for its error.

## 8. Forecasts (`registry/forecasts.csv`)
| Event | P | Why |
|---|---|---|
| `abroad` RULE WINS | 0.30 | a true gain near 0.04, half of what America showed, is seen in 26%; near 0.08 in 66%; family rate 14%; lifted by the 0.26 and 0.57 of Jensen, Kelly, Pedersen |
| `trust` RULE WINS | 0.12 | it needs `abroad` first, then 28% at the American gain |
| mean live Sharpe 2013-2025 abroad above the American one in this file | 0.65 | Jacobs, Müller |

## 9. What each answer changes
- **`abroad` wins:** a confirmation in another market counts as a mark of its own, before a paper lane. **`trust` wins:** the lab orders its candidates by the t of their record; the line of `decision_rules.md` becomes "measured".
- **STATIC STAYS or a second OPEN:** nothing changes, and the question is closed.
- No stake moves by this round.
