# R567 parting_v1: NULL. Most partings close, and the few that do not take the gain back

Run once on 2026-12-22, 06:57 UTC (`results/`), frozen in commit fffa41dbd. 659 fresh coins, Binance and Gate, 2021-01 to
2026-09: 260 events, 102 with calm funding, 87 trades on 24 days.

| bp a day of trades, funding in | mean | t (needs 2.07) | |
|---|---|---|---|
| **3x costs (decides)** | **+68** | **0.35** | without the best day +27 |
| Price only, 3x | +64 | 0.34 | |
| Worst price of each minute, 1x costs (must be ≥ 100) | −282 | −1.24 | |
| Without 10 October 2025 | +56 | 0.28 | 23 days |
| One trade a coin | −80 | −0.32 | 71 trades, 17 days |

- **Verdict NULL:** three of the five conditions fail (t, the 100 bp margin, the worst prices); two hold (without the best day,
  and the halt stress, with no halt to stress). F532 (PASS, 0.20) no; F533 (mean above 0, 0.72) yes.
- **Yield:** a book of five places at 3x costs made 0.28 bp of capital a day (0.06 € on 2,000 €), its best day 53% of it.
- **Shape:** 80% of the trades above 0, median +227, skew −4.0, worst −3,838, best +1,074. By trade the mean is +244, because
  51 of the 87 trades sit on 10 October 2025 (+325). By day, as frozen, one bad day weighs as much as that one.
- No halt, no hole, no unit change. 13 orders found no fill in time.

## Why (read after the verdict, no decision)
- **REEF, 19 January 2025, −3,838.** Binance was 38% dearer at the order and twice Gate's price a day later; its
  contract printed no more volume from 22 January, 10:00.
- **ENJ, 18 and 20 October 2023, −583 and −400.** Gate printed no trade for 26 hours (16 October 13:00 to 18 October 01:00),
  came back about 30% under Binance, stayed there twelve days, then returned from 27% to 0.8% within six hours on
  30 October, Gate's side moving. A contract that stops, returns at another price and rejoins like that was following another
  token or a stale index (assumed: ENJ moved to its own chain that month; the data cannot say which).
- **The mechanism, corrected.** The PREREG assumed stuck capital. Stuck capital explains 10 October. Outside such a day, a gap
  still open an hour later with calm funding is often two different things: a migration, a delisting, closed deposits.
- The loss list of the PREREG had it as reasons 2 and 3. A filter on the size of the gap (these three were 26% or more at the
  order) would have removed them, and would be fitted to three trades: it is not claimed.

## What could invalidate it
- 24 days. A true mean of 156 bp would have passed a little under 40% of the time (`dev.txt`).
- The high-low range of the fill minute costs 217 bp a trade at the median. The truth is between the two rows, unknown
  without books.
- Selection of the coins: the names on both venues in R525's table, delisted ones included when their files exist.

## Deviation from the frozen command
The first start stopped on a coin whose name is in Chinese characters: its address was not percent-encoded. Nothing had
been written or shown. The same frozen files were then run with every address encoded (`urllib.parse.quote`), no other change.

## What it closes
The rule, on Binance and Gate. It does not say that a crash day pays nothing: 10 October 2025 gave +325 a trade here and +225
on the seen coins, one day in five years. Two or three days a year and a pay under the bill: no forward record is opened.

## Critic (2026-12-22, own code)
Every number above reproduced from `trades.csv`, and two trades (REEF, TAG) from the raw minutes. Changed after it: the ENJ sentences,
the two conditions that hold, REEF's last volume. Noted: the filter on gaps of two or more uses the deviation from the usual
gap, not the raw ratio the PREREG names (two events). Not checked by it: the power simulation, the seen coins' figures.
