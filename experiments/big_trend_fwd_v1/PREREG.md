# PREREG: big_trend_fwd_v1 (R574): R573's trend book, on paper, on Kraken

Written on 2026-12-22, before its first day (2026-12-24). A PASS of R573 opens this lane. No money moves.

## 1. What it is for, and what it cannot do
R573 passed on 2011-2019. The gain has shrunk since: 2.6 bp of capital a day from 2022 to September 2026, Sharpe 0.7 (by year, points of capital: +2, +13, +16, −2, +16; without its best month, 1.7 a day). **At that size 98 days are above zero 57 times in 100, and 43 times when nothing is
there: this lane cannot prove the edge or refute it.** It is for three things: the fills, funding and losses of the venue a French client can use; the paper record the lab's money gate asks for; a stop.

## 2. The rule
R573's, unchanged: `daily` and `book` of `scripts/run_big_trend.py`, frozen with it. Each day at 00:00 UTC, for Bitcoin and Ether: the mean over 7, 14, 28 and 56 days of the move divided by its usual
size (cut at 2 either way), times 10% a year over the coin's volatility of 30 days, shared by the square root of the number of coins with a signal (two). Filled an hour later. Kraken's perps `PF_XBTUSD` and `PF_ETHUSD`: hourly closes; the
funding Kraken charged, stamps from 01:00 of the day to 00:00 of the next (whether a stamp is the start or the end of its hour moves a day by 0.15 bp at most); 7 bp a fill (5 of taker fee, 2 of spread and size: assumed). The book is opened on the first day and pays for it.
Daily results are added, not compounded. R573 charged a flat 6 bp a day for being long and paid nothing to the shorts; here both sides pay or receive what Kraken charged, so the two are not the same to a
fraction of a bp.

## 3. Dates
First day held 2026-12-24. **Look 1: last day 2027-03-31 (98 days), read from 2027-04-02. Look 2: last day 2027-12-15 (357 days), read from 2027-12-17** (Kraken serves one year of funding). Nothing is
fetched or opened before. The two dates are in the code; each is read once.
- **A day without a price or with more than two funding stamps missing stops the reading before anything is shown.** It is then fetched again the next day, and if the venue itself lacks the day, the look ends on
  the last whole day before the hole, and the FINDINGS says so.
- **If Kraken renames, replaces or delists a contract,** the book ends on that contract's last whole day. No other contract takes its place.
- At look 2 the days of look 1 are compared with those read then; a change above 1 bp a day is reported.

## 4. The word
- **STOP** at a look if the book has ever been 20% of capital under its highest point since the start. The lane ends.
- **GOES ON** otherwise. There is no PASS: at look 2 the lane closes, and what it leaves is a year of real funding and prices beside the seen years, for the owner's decision and for a future test.
- `lab.gate.go_real()` on the daily nets is printed at each look. It asks for 20 days, a mean above zero, no day under −40% and 55% of days up. **The seen book has 49% of days up (48% since 2022): as good as it was, it
  clears the gate 14 times in 100 at look 1 (8 with the days since 2022), and once in 100 or less at look 2.** That is the gate's shape, not the book's size; whether the gate should be judged otherwise for books of small losses and rare large gains is the owner's to say, before look 1.

## 5. False alarms (days of the seen book, drawn in blocks of 14, 4,000 times)
| True size, as a share of the seen one | Above zero at 98 days | Above zero at 357 | Down 20% by 98 days | Down 20% by 357 |
|---|---|---|---|---|
| 1 | 63 / 57% | 80 / 71% | 0.0 / 0.0% | 3 / 5% |
| 0.5 | 52 / 50% | 63 / 59% | 0.0 / 0.0% | 11 / 11% |
| 0 | 44 / 43% | 47 / 46% | 0.0 / 0.0% | 25 / 23% |

First figure: days of 2020 to 2026; second: 2022 on. The stop cannot fire by look 1, and at look 2 it ends a sound book three to five times in 100. Under zero, costs included, the median is below zero because the
book's days are skewed.

## 6. Reported, not decided
bp a day, t, days up, worst and best day, skew, largest fall, largest day's share, size, funding paid; the same positions in steps of a tenth of the capital, cut to half of the capital at most, never short, and with a prop firm's costs (8.5
bp a fill, 30% a year on what is held).

## 7. Forecasts
Belief on what is left of the seen size: all 30%, half 35%, nothing 35%. With the days of 2022 on: **F578, above zero at look 1: 0.50. F579, the gate passes at look 1: 0.05.**

## 8. Frozen with this page
A Haiku critic read the page and the code before the freeze; its ten points are applied. 6 tests on days computed by hand; 17 one-line errors put in the reader, all caught; both looks rehearsed on made-up prices. A rehearsal on Kraken's held prices
and funding, 5 January to 28 September 2026 (seen): 6.6 bp a day, where R573's code on Binance gives 6.1 on the same days; the difference is the funding. sha256:
- `scripts/run_big_trend_fwd.py` 36ad71f7a533fe9fdbf0b54ea575eda3dbe2949b442bc16a3774613f7cb0bfa6
- `tests/test_big_trend_fwd.py` 2449617871bbf7b4ef57335a9aca305ec7bda74d84b8fcf1b78cfd9f54b57885
- `scripts/run_big_trend.py` dc68ceaa066e82b055cee3ad0479bf49317f88198b139d4b7ce987a8ae78a497
