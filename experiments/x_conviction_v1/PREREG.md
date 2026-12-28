# PREREG: x_conviction_v1 (R945). Should a stake follow the written, updated probability?

## The owner's question (2026-12-26)
Bet more when confidence is high, less when it is low, and move the multiplier as information arrives, instead of a
fixed x3. The lab writes a probability before each result, and on 392 resolved ones they are well calibrated (said 13%,
happened 16%; said 42%, 44%; said 71%, 71%; `python scripts/score_forecasts.py`). Almost all were resolved within a
day, on held data. Whether they order future results is not known.

## Bets (`bets.csv`, frozen with this page)
Sixteen live forward lanes, each with the word that counts as yes, the journal row holding its probability at this
freeze, and the read that decides it. F1054 is written in this commit: R509 passes its first look, 0.25 (the card's
F009 said 0.45 on 2026-11-24, before R510's pass and R943's measure of the decay).

## Updates (the dynamic part)
When information arrives before a bet's deciding read, a new journal row is appended with forecast_id `R945-<bet>`
(for example `R945-R1416`). Rows are never edited. The latest such row written before the deciding read is opened
is that bet's updated probability; without one, the frozen row stands.

## Read (once, when every bet has its word, or on 2027-09-30, whichever comes first)
`experiments/x_conviction_v1/reads.csv` gets one row per bet read by then (bet, yes 0/1, read_utc, source). Bets not
read by then are dropped. `python scripts/run_x_conviction.py` prints:
- the equal-stake success rate: mean of yes;
- the static-confidence rate: sum(p0 x yes) / sum(p0), p0 the frozen rows;
- the dynamic-confidence rate: the same with the updated probabilities.
**Word: HELPS** if the dynamic rate is above the equal rate and at least the static rate; otherwise **NOT**.
Printed with no word: the Brier scores of p0 and of the updated probabilities.

## Power
Sixteen bets with mostly low probabilities cannot separate a small effect from luck: this is a monitor. It can be
continued with new bets under a new round.

## Multiplicity and trials
3 (equal, static, dynamic).

## Forecast (registry/forecasts.csv, this commit)
F1055: the word is HELPS: 0.65.

## Inputs
`bets.csv` (sha256 in `PREREG.sha256` of this page only; the bets file is committed with it). No market data is read.
