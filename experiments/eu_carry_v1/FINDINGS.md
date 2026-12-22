# R566 eu_carry_v1: NULL. The gap between One Trading and Bitstamp had closed by October

Run once on 2026-12-22 (`results/attempt.txt`), frozen in commit daffe9bbe. Days 2026-10-01 to 2026-12-21, nine coins.

| | bp a day | on 2,000 € a day | week-clustered t (needs 2.20) |
|---|---|---|---|
| **Whole net, 2x costs, leverage 2 (decides)** | **0.90** of capital | 0.18 € | 2.26 |
| 1x / 3x costs | 1.18 / 0.62 | 0.24 / 0.12 € | |
| Funding only, 2x costs | 0.59 | 0.12 € | 2.03 |
| Always long One Trading, short Bitstamp | 0.51 | 0.10 € | 1.13 |
| One day late | 0.67 | 0.13 € | 1.76 |
| One Trading's app fee (20 bp a side; other costs at 1x) | 0.43 | 0.09 € | 0.85 |
| 3-month bill | 1.21 | 0.24 € | |

- **Verdict NULL:** t passes, the mean is below the bill. F520 (PASS, 0.40) resolves no; F521 (mean above 0, 0.78) yes.
- Shape: 57% of days above 0, skew −0.51, worst day −22.7, best +17.2, worst week −8.5 (sum, bp of capital). October 0.97,
  November 1.14, December 0.45. By coin from −1.4 (XRP) to +3.7 (LINK); without LINK 0.55 (t 1.24). Six flips.
- Checks: September's gaps equal the development files on 252 coin-days (largest difference 0.0 bp); coverage 98.8% on
  every coin (one settlement of One Trading is missing on one day).

## Why (read after the verdict, no decision)
| mean over coins, bp a day of notional | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|
| paid by a long on One Trading (negative: the long receives) | −8.9 | −9.0 | −2.9 | −1.3 | 0.6 | 0.4 | −1.5 |
| received by a short on Bitstamp | 1.0 | 3.9 | 8.4 | 5.9 | 1.2 | 0.8 | 0.2 |
| gap | 9.9 | 13.0 | 11.3 | 7.2 | 0.6 | 0.3 | 1.6 |

- **Both sides of the rent closed.** One Trading's discount went inside its flat zone of 5 bp (71% of October's
  settlements and 76% of November's pay the interest term to within 0.02 bp; 41% and 43% to the last digit), and Bitstamp's premium fell to its own (30% of
  settlements at zero). The halving of 24 September explains little: it halves an excess that had mostly gone.
- The rule still earned more than the mean gap (0.3 to 1.6) because it changes side by coin, but not enough.
- A trailing rule says when to be in: with the gap at 2 bp or less, there is nothing to hold.

## What could invalidate it
- One quarter, with a fall of bitcoin from about 84,000 to 45,500 dollars. The rent may come back with leveraged longs.
- The price leg uses One Trading's mark and Bitstamp's daily close, not fills. It added 0.3 bp a day here; funding alone
  is 0.59.
- Costs were measured on one night.

## What it closes, and what stays open
It closes "hold this pair now". It does not close the venues: a monitor that opens only above the bill plus the round trip
(28 bp at 2x, so about 2.1 bp a day if held a month) costs nothing to keep. No access question to settle for this pair today.

## Critic (2026-12-22, after the run)
A Haiku critic rebuilt the book from the raw settlements with its own code: 0.900 at 2x, t 2.258 on 12 weeks, 1.185 and
0.616 at 1x and 3x, 0.595 for funding alone, 57.3% of days above 0, skew −0.51, the September overlap and the monthly
table. All agree. It did not rebuild the always-long and app-fee rows. Three labels above were corrected for it.
