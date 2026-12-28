# PREREG: x_goldweekend_v1 (R947). Is a week-end move on a 24/7 market given back when the real market reopens?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R947
- **Owner (single writer):** Kiro
- **Date registered (UTC):** 2026-12-26

## Question
The copper week-end bet (R1418) rests on 24 to 36 week-ends of 2026. The same mechanism has a history of almost six
years that nobody here has read: tokenized gold (PAXG) and the euro (EUR/USDT) trade through the week-end on Binance's
spot market while the gold and currency markets are shut (rule L155: older history first). Over those years, does a
week-end move come back around the Sunday reopening?

## Data
`data.binance.vision` spot 1-hour klines, PAXGUSDT and EURUSDT, months 2021-01 to 2026-09, each archive checked against
its published `.CHECKSUM`. No 2020 row (reserved, `docs/GATES.md`) and nothing from 2026-10-01 on. Disclosed: a probe
fetched the two January 2021 archives to `/dev/null` to see that they exist; no price was looked at. `msnr_v1` used
PAXGUSDT hourly candles for chart levels and `pcares_v1` names it in an exclusion list; no lane read a week-end of it.

## Rule (R1417's, unchanged; the euro's bar and cost are R1401's)
- **Move:** from the last trade before Friday 20:00 UTC to the last trade before Sunday 20:00 UTC, in logs.
- **Trade:** if the move is at least the bar (gold 20 bp, euro 10 bp), take the other side at the first price after
  Sunday 20:00 UTC and close at the first price after Monday 00:00 UTC.
- A week-end where one of the four hours used has no trade is left out.
- **Costs, there and back:** gold 8 bp and euro 3.9 bp (those of the perpetual contracts where the bets would trade,
  not Binance's spot fee). Doubled costs shown.
- Week-ends with a Friday from 2021-01-01 to 2026-09-25.

## Decision, for each of the two markets
Over the trades after costs:
- **HOLDS:** mean above zero with one-sided p <= 0.05 (Student), and still above zero without the best trade.
- **FADED:** mean at or below zero.
- **UNDECIDED:** anything else, or fewer than 30 trades.

## Printed with no word
Before costs; doubled costs; each year; winter (the reopening is at 23:00 UTC) against summer (22:00); and the control:
the same trade a day earlier while the market is shut (move Friday 20:00 to Saturday 20:00, out Sunday 00:00). If the
control pays as much, the return is the bounce of a thin market and not the reopening.

## What the word changes (written before the read)
For the copper week-end bet (R1418, written 0.38): gold HOLDS -> 0.45; FADED -> 0.28; UNDECIDED -> unchanged.
No stake follows from this page: the spot market's fee (10 bp a side) is above the move looked for.

## Forecasts (registry/forecasts.csv, this commit)
F1062: gold HOLDS: 0.30. F1063: euro HOLDS: 0.20. F1064: gold's mean before costs is above zero: 0.70.

## Trials
2 (one rule, two markets).
