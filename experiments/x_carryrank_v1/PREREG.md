# PREREG: x_carryrank_v1 (R944), does ranking perps by their funding still pay on a venue the owner can use?

## Why
A web harvest for the owner (research/intake/harvest_20261226.md) found Dong (2026), "Carry and Momentum in
Cryptocurrency Perpetual Futures" (Zenodo 10.5281/zenodo.25529039, fetched in full 2026-12-25; not peer reviewed; LLM
help disclosed). On 63 Binance perps, 2020-02..2026-11, long the lowest-funding names and short the highest, it reports
a Sharpe of 1.21 (top 30, quartiles) and 1.63 after 2024, net of 5 bp a side. The lab's R302 read a near relative on
Binance (quintiles of the top 150 or 50, 3- or 30-day funding) as NULL, with 2024-2026 at -7.2 bp/day.

## First-principles card (docs/reviews/back_to_basics_20261224.md §5)
1. Source: risk transfer. Levered buyers of the crowded coins pay funding to whoever takes the other side.
2. Why large players leave it: coin-level capacity and the price risk of the long-short book; partly crowded already.
3. What kills it: funding compresses (the paper: 12.3%/yr to 2.9%/yr), crowding, or price moves against the crowded
   side stop paying. Observable first: the mean funding spread between the two legs.
4. Capacity: 30 coins, at least a few million dollars; an account of 2k-50k EUR is small beside it.
5. Worst case: a squeeze in the short leg. Venue failure (Hyperliquid) takes the margin.

## Disclosure (seen before this freeze)
The paper's Binance numbers and R302's Binance numbers. No statistic of this rule on Hyperliquid has been computed by
anyone in this repository that the author found (registry/rounds.csv, registry/methods.csv read for it). Held data:
data/allvenue_funding (docs/provenance/allvenue_funding.json). power.json uses random scores only.

## Data (rows before 2026-10-01 only, filtered at read time)
Daily bars and the funding panel of data/allvenue_funding. Hyperliquid: main dex (no ':'), from 2023-05-01. Binance
USDT perps from 2021-01-01 (2020 is the GATES holdout). Daily funding is the sum of the hourly rows settled in
(d 00:00, d+1 00:00].

## Rule (lab/carryrank.py; the paper's Algorithm 1)
- Universe at the close of day d: traded on d, at least 20 traded days in the last 30, the 30 with the largest mean
  dollar volume over those 30 days.
- Carry score: mean of the tie-averaged ranks of minus the mean daily funding over 3, 7 and 14 days.
- Book: long the top quarter of scores, short the bottom quarter, 50% of capital each side, ties and the cut name
  taking equal parts.
- Seven overlapping tranches held 7 days, netted and rescaled to 100% gross; traded at the close; cost on turnover
  against the drifted weights. Longs pay positive funding.
- Hyperliquid cost 4.5 bp a side, also at 2x and 3x.

## Decisive test H1 (gate 0, read once)
Hyperliquid, carry_top30, 2x costs, returns of 2023-06-11..2026-09-30: daily net minus cash (1.13 bp/day, since
Hyperliquid pays nothing on the margin) with a Newey-West (lag 7) t of 2.0 or more: PASS. Otherwise NULL.
Power (power.json): the MDE80 at t 2 is 28.6% a year (Sharpe 1.56). A true net Sharpe over cash near 1 would pass less
than half the time, so a NULL does not show that the effect is zero.

## Labels (no verdict)
Hyperliquid: 1x and 3x; momentum (7, 14, 28 days) and the netted half-and-half mix; linear-rank carry over all
eligible coins; carry delayed one day; by year. Binance top-30 carry, momentum and mix at 5 bp (the paper's) and 9 bp,
2021-2023 and 2024-2026. Trials: 25.

## What follows
- PASS: a forward lane is registered separately before any money; no stake from this read.
- NULL: the idea stays closed (R302 and this); the board says so.
- Survivorship: Hyperliquid's bars come from a live API and may miss coins removed early; 133 of 473 symbols stop
  before 2026-09, so removed coins are present in part. State it with the result.

## Forecasts (registry/forecasts.csv, this commit)
F1050 H1 PASS: 0.25. F1051 Binance carry_top30 at 5 bp, 2024-2026, Sharpe 1.0 or more: 0.45.

## Inputs (sha256)
| File | sha256 |
|---|---|
| lab/carryrank.py | 7a46ab9d6efd1e0515f1b502f42a91ec9b112ec1028f8e170c660794fe42efdf |
| experiments/x_carryrank_v1/power.json | 2cd991a02223aefeb58adb309eb6541636bd4541a74fba2abc95f4942d2280b6 |
| docs/provenance/allvenue_funding.json | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| scripts/run_x_carryrank.py | ef321413cbd954b6021c072260e6582977f3075dac833092fc3c86fef16b7819 |
