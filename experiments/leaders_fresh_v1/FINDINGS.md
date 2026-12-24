# FINDINGS R590 / M618 `leaders_fresh_v1`: outside the 50 most traded names, the day's leaders are not seen to keep leading

**Answer of the frozen rule: ABSENT.** Read once, 2026-12-24: names ranked 51 to 150 by volume, 1,432 New York days from January 2021 to September 2026, R300's rule unchanged.

| Gain a day of one unit long and one unit short, bp | Before costs (t) | Cost at Lighter's line | Net (t) | 2021 to 2023, before costs | From 2024, before costs (t) |
|---|---|---|---|---|---|
| **ranks 51 to 150 (never read)** | **+10.4 (+0.91)** | 22.5 | **−12.0 (−1.05)** | −8.6 | +30.9 (+1.56) |
| ranks 51 to 100 | −0.6 (−0.04) | 18.8 | −19.4 (−1.39) | | |
| ranks 101 to 150 (1,222 days) | +28.8 (+1.71) | 27.0 | +1.9 (+0.11) | | |
| *ranks 1 to 50 (read before by R300)* | *+72.6 (+4.18)* | *10.0* | *+62.5 (+3.60)* | | |

- On 2,000 € bought and 2,000 € sold: −2.40 € a day after costs, beside 0.24 € for cash. 43% of days above zero, skew +0.4, best day +29%, worst −32%; 35% of the 69 months above zero, −50 € a month on average, worst −37% (February 2026), best +47% (May 2025) (`results/read.txt`, `results/after_read.txt`).
- **The two books are weakly linked:** correlation 0.12 on the same days; the gain that the 50-name book does not explain is +4.6 (t 0.41).
- **36 positions of 15,924 that moved by half or more make +14.1 of the +10.4 a day; without them −3.7** (weights of the headline; `read.txt` prints +14.4 and −1.5 with each group counted as half every day).
- The third of days when leaders and laggards are far apart gives +50.0 before costs (t 1.93), the third when they are close +13.8, the middle one −31.0: no steady order.

## What it means
- **"A habit of traders, there for every name" is not seen on the hundred names together, and is under half the old gain there:** the top of the 95% range is 33 bp. Taken alone, ranks 101 to 150 (up to 62) and the years from 2024 (up to about 70) stay undecided.
- **It does not settle the 50 names.** Two readings are left, and this test cannot tell them apart: the effect belongs to the names everybody watches, or R300's gain is partly an accident.
  - For the first: the gain is above zero in each of the six years since 2021, of which 2024 to 2026 had no part in choosing the rule, and in 2020, read blind (R392: +120 before costs; it missed its bar by a hair, p 0.0012 for 0.001, and ten days make 69% of it).
  - Looking back on the names already read (`results/after_read.txt`, not a test): ranks 1 to 25 alone give +52.3 (t 3.67), ranks 26 to 50 alone +16.2 (t 0.82, worst day −193%); in the 50-name book, picks ranked 1 to 10 gain 65 bp, 11 to 25 and 26 to 40 42, 41 to 50 −2 (errors 15 to 20).
    That leans towards the large names, no more: neighbours differ by under two errors, and ranks 101 to 150 (+28.8) break the order.
  - Against it: 5 names of 461 make 22 of the 72.6 bp (and the 5 worst cost 10).
- **For the paper lane on Lighter (R457):** it holds the 50 most traded names, not these; nothing here changes its rule. My chance of its passing falls a little, because the mechanism I assumed (American buyers chase what has risen) should have shown in both.

## What could make this wrong
1. Hourly closes are last trades; on thin names they are a poor price. One hour later: +5.1 before costs.
2. The cost is a line drawn through today's names, not quotes of those years; the word does not depend on it (ABSENT is read before costs).
3. The power was computed with the deviation of the 50 names; the real one was lower (432 against 540 to 600 assumed), so the test was sharper than promised.
4. Group B has no book on 210 of the 1,432 days, 207 of them in 2021 (the protocol said 221, counted on the calendar).

## What it closes, what stays open
- **Closed:** widening R300's rule to ranks 51 to 150.
- **Open:** the 50 largest names (the 25 largest were picked after looking). New evidence can only come from days not read: the paper lane, or the years before 2020.
- Forecasts: PAYS no, REAL no, UNDECIDED no, ABSENT yes, REVERSED no, above zero from 2024 yes, large distance above small yes.
