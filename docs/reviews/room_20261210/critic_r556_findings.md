# Critic of R556's FINDINGS (Haiku, 2026-12-10), with my checks

The critic reproduced every rate, count, coin-year and interval of sections 1-3 from `summary.json`, `by_year.csv`
and `tokens.csv` (89.47 coin-years, 11 failures), and the translation values. It did not open the probe.

| Item | Critic | My check | Answer |
|---|---|---|---|
| 1 BLOCKING | "under the 1.52 bar" is a money verdict | Confirmed | Removed; section 4 says no verdict |
| 2 BLOCKING | "leaves 0 to 0.3" hides a sign; basis unstated | Confirmed: +0.23 / −0.31 | Both signs given, gross basis named, net 1.92 cited |
| 3 BLOCKING | Headline omits the PT holder's live cell (15.0%) | Confirmed | In the title and section 4 beside the primary |
| 4 BLOCKING | "Inside the band" pooled over promises; at Y 2.8 h* is 9.3/6.2/4.8% | Confirmed | Written; F157's yes is marked not a pass |
| 5 BLOCKING | "0.87 of entry" unsourced | Not confirmed: `experiments/pendle_pt_fix_v1/FINDINGS.md:85-86` give E 0.867 and 0.865 | Cited with path:line |
| 6 BLOCKING | This review file did not exist | True at the time | This file |
| 7 | Remove the five tokens' 1.35 coin-years too | Confirmed | 6 / 88.1 = 6.8% |
| 8 | 0.72 should be 0.71 | Confirmed (0.715) | Fixed |
| 9 | Two sUSDaf addresses | Confirmed | `0x0abd…` named as the failure |
| 10 | lvlUSD false alarm stays in carry | Confirmed | Carry without it 11.3% written |
| 11 | yUSD/vyUSD peaks unchecked | Checked post hoc: peaks set 2025-11-19 by a steady rise; 56/137 and 63/96 quotes within 2% | Written |
| 12 | Sources of non-results numbers; eACRED ×2 | Confirmed | Sources named; two addresses named |
