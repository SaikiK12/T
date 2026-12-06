# FINDINGS: bitstamp_gap_v1 (R549). Bitstamp perps carry a funding gap to Hyperliquid that clears 2x costs on funding alone: DATA_PASS (mechanism screen)

**Verdict: DATA_PASS by the frozen rule**, on funding only (no price leg, margin, basis risk or capacity).
Window 2025-12-05 .. 2026-11-30, 361 days, 13 coins, R275's trailing 14-day sign rule, 10 slots.

| Cost level | Net, one-leg notional, annualised | NW t (lag 10) | First half / second half | Top-10-day share |
|---|---:|---:|---:|---:|
| 1x (2 bp Bitstamp + 4.5 bp Hyperliquid per leg-side) | +9.95% | 9.13 | +9.3% / +10.6% | 0.095 |
| **2x (decision)** | **+8.35%** | **7.26** | **+8.1% / +8.6%** | 0.106 |
| 3x | +6.74% | 5.51 | +6.9% / +6.6% | 0.124 |

- **Registry:** R549, 1 trial, registered `REGISTERED/PENDING` before the measurement. PREREG sha256 `bb70a079…`; the
  runner verified all 43 pinned inputs before and after the read. Forecast P(DATA_PASS) 0.20 (revised from the drafted
  0.15 after a unit check, before the freeze); outcome 1 (F118).
- **Every coin is positive at 2x** (13 of 13). Per coin: BTC +1.4%, ETH +7.6%, SOL +10.7%, XRP +4.5%, DOGE +7.7%,
  SUI +4.7%, ADA +6.5%, AVAX +6.4%, LINK +11.0%, ENA +4.2%, HYPE +15.6%, TAO +24.9%, ASTER +7.5%.
- **Gap statistics:** mean |G| 14.7% a year pooled, mean signed G only 3.0%, sign persistence 87% of days, Bitstamp
  zero-print share 34.9% (ENA 100%, TAO 17%). The position was long Bitstamp / short Hyperliquid on 54% of days and the
  reverse on 19%.

## Post hoc, descriptive (computed after the decision from the saved daily series; decides nothing)

- **The frozen t is inflated by position persistence.** The 2x series gives NW t 7.26 at lag 10, 5.72 at lag 20,
  4.63 at lag 40 and 4.26 at lag 60. A 30-day block bootstrap (2,000 draws) puts the 2x mean at **+6.2% to +11.7%**
  (5th to 95th percentile) with no draw at or below zero.
- **Capital basis.** +8.35% on one-leg notional is about **+4.2% on two-leg capital** at 1x margin per leg, which is
  the 4.13% bill. After the owner's 31.4% flat tax it is +2.9%.
- **Where the earnings come from:** the rule earns 12.2% a year per active day when long Bitstamp and 20.5% when short,
  so it harvests dispersion between the venues, not only Hyperliquid's interest-term floor.

## What the screen got wrong, and the check that fixed it

- **ENA is a ghost.** A volume-only look at the Bitstamp daily bars (after this run, before R550) showed ENA has 4 bars
  in the 360-day window, and its funding prints are all exactly zero. The funding gap is positive by Hyperliquid's
  floor, unearnable by a market that does not trade. R549's primary rule keeps such days. R550 corrects this with a
  conservative rule and reports the old behaviour as a variant. R549's number therefore overstates by about the
  size of the missing-price days: 5.9% of its funding gross.
- **The sample-A period (2025-02-22 .. 2025-12-04) is not usable.** Bitstamp's earliest BTC bars trade 0.001 BTC;
  top-10 days carry 86% of its net and BTC's mean |G| is 208% a year. It is reported in `summary.json` and not read.

## What this does not show

The Bitstamp funding formula is unread (an Imperva bot challenge blocks the specification; `docs/reviews/room_20261204/
bitstamp_verify.md` §1.4). The unit was checked against the live premium in three reads (ENA premium -0.153% with a
print of -0.0249%; ETH -0.022% with -0.0038%; BTC -0.026% with exactly 0, inside a zero band), which is consistent
with a fraction per 8 hours and with a dead zone, and is not a verification. Whether prints are paid as published,
whether a French resident can trade the perps (directly at -0.5/+1.5 bp, or via Robinhood Europe at 2 bp + 0/2 bp),
and the AMF's treatment are all unverified. The follow-up price-leg test is R550.

## Forecasts

| Forecast | Event | P | Outcome |
|---|---|---:|---:|
| F118 | R549 reads DATA_PASS | 0.20 | 1 |
