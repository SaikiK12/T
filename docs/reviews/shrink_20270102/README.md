# Headline shrinkage study (triage haircut), 2027-01-02

This is a read-only study at commit `b0eaaa5b5` of how much headline PnL claims shrank once verified (verified ÷ first figure), with 74 rows and 70 included. The table is [`shrink.csv`](shrink.csv).

## Results

- Overall median **0.26** (IQR −0.23 to 0.63; bootstrap 95% CI for the median −0.05 to 0.45).
- **29/70 (41%)** ended at zero, negative or ARTIFACT.
- Per family (28 families) the median is **0.17**.
- Established venues: median **0.22** (n=42, 43% failed).
- Young venues (trade.xyz, Lighter, Paradex, Robinhood share tokens): median **0.08** (n=19, 47% failed).
- Candle-based passive fills: median **0.51** (n=8, 25% failed), too few to conclude.

## Exclusions

- R577 and R1442 (Sharpe ratios, not PnL units)
- R1421 (an incremental overlay difference)
- R519/R520/R527 (duplicate lane; R521 is the primary row)

## Triage rule

Fixed now before any new claim uses it: expect about **25%** of a new paper €/day claim. A lane targeting 1 €/day should show about **4 €/day** on paper (about **4.5 €/day** on established venues) before it gets a frozen test. This is a triage filter only and never replaces a frozen read.

## Caveats

The sample was assembled by hand. Variants of the same idea are correlated. There is selection bias (ideas somebody chose to recheck). The venue and fill classifications are the auditor's own reading. The confidence interval is wide.
