# R1442 / M662 `companion_v1`: once a strategy pays, which second one is held with it?

- **Registry id:** R1442. **Family:** portfolio. **Method:** M662 (parents M601, M607; rounds R576, R580, R599).
- **The owner, 2026-12-30:** always have a strategy "qui aille dans le sens contraire", know them all, "comprendre… ce qui pourrait en fait faire des meilleurs gains". In technical words: choose a companion by its correlation with the strategy held, by its gain on that strategy's bad months, or by the Sharpe ratio of the two together.
- **What the lab knows.** Sharing money equally is not beaten by estimated weights (R576, R580: [the rulebook](../../docs/methods/decision_rules.md), rows 7 and 8). Which companion to take was never asked: a search of the pages for "companion", "opposite strategy" and "worst of times" finds nothing. The field: Harvey, Hoyle, Rattray, Sargaison, Taylor and Van Hemert, "The Best of Strategies for the Worst of Times" ([author copy](https://people.duke.edu/~charvey/Research/Published_Papers/P140_The_best_of.pdf)): over the eight worst falls of American shares, 1985 to 2018 (14% of the days), puts make +42.4% a year, a three-month trend with purchases of shares capped +35.1%; over all days −7.4% and +7.6% (Exhibit 2, before costs).
- **Formula, two books at the same swing:** S = (S₁ + S₂)/√(2(1 + ρ)). An opposite without a gain of its own (S₂ = 0) lifts S₁ only if ρ < −1/2. So a link must be strong **and last** to replace a gain.
- **Use:** the line "which second bet" of the rulebook, for the leads in waiting (week-end orders, people-only orders, volunteer, carry). No stake follows from it.

## The question, frozen
- **Data.** Outside America: the monthly long-short returns of [Global Factor Data](https://jkpfactors.com) (Jensen, Kelly, Pedersen), `data/jkp_202612`, countries joined in R580's blocks by its own loader; America is left out. They were read for other questions (R576's rules on what to believe and how to share); no companion was ever chosen there. The years are the same as America's, and so are most factors: this is the same question abroad, not a later time.
- **A cell:** a block and a start (January 1988, 1991, … 2015): 60 months known, the next 36 are the answer, factors without a gap in the 96 months (one that disappears is left out for every way alike). Fewer than 10 factors worth holding: no cell.
- **Worth holding:** a yearly Sharpe above 0.3 over the known months. Each of them in turn is the one held; its companion is one of the others, both at the same past swing, for the 36 months. Before any cost.
- **Ways:** `opposite`, the lowest past correlation; `covers`, the best mean in its worst tenth of past months; `together`, the best (S₁ + S₂)/√(2(1 + ρ)); `alone best`, the best past Sharpe; `random`, the mean over all possible companions. Beside: `one` (no companion) and `all` (all of them, same swing).
- **Score:** the yearly Sharpe of the two over the 36 months, averaged over the strategies held, then over the blocks of a same start. The later windows do not overlap. t over the starts (at most ten).

| Contrast | Word at t ≥ 2.5 | At t ≤ −2.5 | Between |
|---|---|---|---|
| A: `together` less `opposite` | GOOD FIRST | OPPOSITE FIRST | UNDECIDED |
| B: `opposite` less `random` | OPPOSITE BEATS CHANCE | OPPOSITE HURTS | UNDECIDED |
| C: `all` less `together` | HOLD ALL | HOLD THE PAIR | UNDECIDED |
| D: `together` less `alone best` | THE LINK HELPS | THE LINK MISLEADS | UNDECIDED |

Whether a link lasts is read in the row "link after", not in B's word. A's word alone does not recommend `together`: D says whether it adds anything to taking the best one.

- **Seen before this page,** America, 1965 to 2018, 18 starts ([output](results/learn.txt)): one 0.68, random 0.93, opposite 1.16, covers 1.60, together 2.12, alone best 2.22, all 2.41. A +0.96 (t 6.4), B +0.23 (t 4.5), C +0.28 (t 1.2), D −0.10. Of a past link of −0.53, −0.29 is left.
- **Tries:** a first pilot with 60 months after and starts every five years gave the same order; it was changed to 36 so that the windows do not overlap.
- **False words** (a critic's made-up worlds, 10 starts, 60 strategies of equal true Sharpe 0.5): without any link, A GOOD FIRST 0.5%, B OPPOSITE BEATS CHANCE 0.5%, but C HOLD ALL 100%: with equal strategies, holding all of them is better by arithmetic; C says only by how much here. With three common factors, A says OPPOSITE FIRST 23% of the time and B OPPOSITE BEATS CHANCE always, as they should.
- **Forecast:** A GOOD FIRST 0.85, B OPPOSITE BEATS CHANCE 0.65, C HOLD ALL 0.45, D THE LINK HELPS 0.08.

## What it cannot say
- These factors were published because they had worked; before their paper their "future" is part of what made them known, and that favours `alone best` and `together`. Ten starts, five or six blocks that move together.
- Before costs; nobody holds 100 factors on 2,000 €. A month hides a crash of one day.
- Stock factors, not our leads: the rule goes from one to the other by the formula only.

`python scripts/run_companion.py read`, once.
