# FINDINGS: noise_area_v1 (R572): NULL on other markets, AGAINST after the paper

Read once on 2026-12-22, after the freeze of the same day (commit b81ea5117). `results/decision.json`; the files read: `DATA.sha256`.

## The answer
The published same-day trend rule earned 4.7 bp of capital a day on the two US indices from 2011 to 2024. **On the 20 months after the paper it loses 3.3 a day (95% range −12 to +5). On the DAX and
the FTSE, 16 years whose returns nobody here had read, it makes 0.2 a day, under cash (1.2).** On 2,000 €: −0.67 € a day and +0.03 € a day, against 0.24 € for a three-month bill. No paper lane, no money, no
prop-firm ticket for it.

## By year first (net at 1x, one minute late, % of capital)
| | 2011 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 (to Sept.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S&P 500 and Nasdaq (seen to 2024) | +20 | +21 | −8 | +9 | +9 | −12 | −4 | +39 | +1 | +20 | +23 | +21 | +6 | +14 | **−9** (from Feb.) | **−5** |
| DAX and FTSE (never read) | −6 | +14 | +3 | −3 | +10 | −15 | −4 | +13 | +3 | +6 | −16 | 0 | −25 | +5 | +14 | +7 |

## The table
| | Sessions | bp a day at 1x / 2x / 3x | t by month | Sharpe | Days up | Skew, days | Worst month | Best month |
|---|---|---|---|---|---|---|---|---|
| **DAX and FTSE (decides): NULL** | 3,904 | +0.2 / −1.3 / −2.7 | 0.1 | 0.03 | 30% | +2.2 | −8.6% | +11.7% |
| — DAX alone | 3,860 | +1.1 / 0.0 | | 0.18 | | | | |
| — FTSE alone | 3,826 | −0.6 / −2.5 | | −0.10 | | | | |
| **S&P 500 and Nasdaq after the paper (decides): AGAINST** | 414 | −3.3 / −4.9 / −6.5 | −0.8 | −0.58 | 25% | +3.3 | −8.3% | +6.1% |
| — S&P 500 alone | 413 | −5.0 / −7.1 | | −0.87 | | | | |
| — Nasdaq alone | 413 | −1.2 / −2.3 | | −0.20 | | | | |
| Nikkei (outside the decision) | 3,901 | +1.3 / −1.2 / −3.6 | 1.3 | 0.30 | 21% | +2.5 | −5.9% | +10.1% |

- **After the paper the loss is before costs:** −2.9 bp a day on the S&P 500, −0.2 on the Nasdaq. The months are 4.8 times likelier under zero than under the seen Sharpe (ratio 0.21, bar
  one third). Against half of the seen Sharpe the ratio is 0.54, silent: **a halved edge is
  not excluded.** The gap with the seen years is 8 bp a day, 1.7 standard errors (4.5 bp for these months, 1.4 for the seen years). "Years" in the ratio is sessions ÷ 252.
- **On the DAX and FTSE** the gross is 2.2 and 1.2 bp a day; a fill can cost 0.45 and 0.20 bp before the gain is gone, and the prop firm's half spread alone is 0.22 and 0.30.
- **The shape is the one we look for, and it does not pay:** seven days in ten gain nothing, and the skew of both books is above 2.
- **The delay:** filled with no delay, the DAX and FTSE make +1.7 a day (t 1.3); five minutes late, +1.6; one minute late, +0.2. One minute after the half hour is the worst of the three fills on all
  five markets (gross, these windows). Seen after the read, and smaller than a spread.
- **Both markets since October 2024:** +4.0 at 1x, +2.4 at 2x (t 1.1). From February 2025 on, the US indices lose. Not a result.

## What the formula says (measured after the verdict; nothing depends on it)
Travel ratio of each market (`docs/methods/same_day_trend.md`), all years: Nikkei 1.15, Nasdaq 1.13, S&P 500 1.12, DAX 1.07, FTSE 1.03. The rule's gross follows: 3.7, 5.7, 5.1, 2.2, 1.2 bp a day.
Needed at 1x: 1.07, 1.02, 1.04, 1.01, 1.03. **The FTSE sits on its line (1.027 for 1.031) and the rule loses there after costs;** the four others sit above it and
make something after costs over the 16 years. After the paper the ratio of
the US indices is still 1.09 and 1.13, with a standard error near 0.13: twenty months cannot say whether the days changed or the rule had bad luck.

## What could make this wrong
- Bid quotes from one free source, not trades; an average price weighted by time, not by volume.
- FTMO's spread of one morning stands for 16 years.
- March to July 2023 are missing, and the days left of that year sum to −25% on the DAX and FTSE; without 2023 their mean would be 0.8 bp a day, still under cash.
- The rule is one rung. The formula says the days of an index do travel further than chance on four markets of five; a better way to hold the move is not excluded, and nothing here shows one.

## Forecasts
F570, other markets PASS at 0.22: no. F571, SUPPORTS at 0.20: no. F572, AGAINST at 0.25: yes.

## What follows
- PROP3 is closed: no variant.
- **For prop firms:** no confirmed edge fits them today, so no ticket.
- **For the lab:** the authors' months were real and reproduced to 0.94, on 14 years, t 3.4. That was not enough. A published result is worth its unseen part only.

A Haiku critic recomputed 61 figures from the saved files; its corrections are in the text above.
