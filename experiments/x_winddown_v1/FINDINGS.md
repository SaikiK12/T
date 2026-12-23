# FINDINGS: x_winddown_v1 (R876), dYdX governance wind-downs into FINAL_SETTLEMENT

PREREG `4535a107` frozen in 9331eda80 after power (counts only) and before any gap statistic. Run:
`OMP_NUM_THREADS=1 .venv/bin/python scripts/winddown.py run` -> `results/summary.json`, `results/markets.csv`,
`results/trades.csv`; post hoc percentiles in `results/posthoc.txt` (not in the PREREG). Gate 0, seen data only (every
request ended before 2026-10-01). 22 trials. Review: `docs/reviews/dydx_winddown_20261223.md`.

**Verdict: NULL for the owner. T2 INCONCLUSIVE under the frozen rule (7 day clusters < 10), T1 gap not significant and
driven by dead books, T3 NULL; capacity about 39 USD per market (median).**

## Sample
30 passed proposals (voting end 2024-06-11..2026-09-04), 203 (proposal, market) rows; 197 markets in 27 proposals and
24 voting-end days have wind-down-window (W) hours with both a mid and an oracle. Proposal 198 (15 clob pairs) names no
ticker and is excluded. The oracle stays frozen after the settlement tick in 98.5% of markets, as the rule says.

## T1, the gap (mid minus oracle, bp; day clusters, CR1)
- Mean of per-market W means +20.0 million bp (t 1.11): three markets without normal-window candles carry it. On the 194
  others +1,168 bp (t 1.87). Median +23.9 bp; p10 -24.3, p25 -0.4, p75 +2,473, p90 +4,660 (post hoc).
- 27.4% of markets have a negative mean; 64 of 197 sit beyond 1,000 bp in absolute value.
- W minus the normal window N (14 to 7 days before submission): -0.41 million bp (t -0.97); absolute: same.
- By hours to settlement (0-24, 24-48, 48-72, >72): t 1.06, 1.09, 0.90, 1.39; none significant.
- Liquidity terciles are degenerate: 190 of 194 markets had a median hourly USD volume of 0 in N (both cuts 0).
- Persistence: hourly AR(1) 0.97, half-life 24 h (11,290 adjacent pairs).
- Reading: the books of wound-down markets are mostly empty, so `orderbookMidPriceClose` is a stale or one-sided quote,
  not a price anyone can trade at.

## T2, money (frozen capture rule, Binance USD-M hedge)
| costs | trades | day clusters | mean net bp (t) | mean excess over cash bp (t) | median hold d | net per capital-day |
|---|---|---|---|---|---|---|
| 1x (19 bp) | 11 | 8 | +608 (1.22) | +607 (1.21) | 1.63 | 413 bp |
| 2x (38 bp) | 10 | 7 | +643 (1.16) | +641 (1.16) | 1.69 | 423 bp |
| 3x (57 bp) | 10 | 7 | +621 (1.12) | +620 (1.12) | 1.40 | 441 bp |

- Frozen verdict: **INCONCLUSIVE** (fewer than 10 day clusters trade at 2x). Per-proposal clustering gives the same t.
- At 2x the trades are -1,070, -143, +37, +112, +117, +240, +337, +364, +1,156, +5,280 bp (median +178). The top trade
  (NMR-USD, proposal 350, entry gap +11,741 bp) had 0 USD of open interest; without it the mean is +128 bp.
- Split at 2x: dYdX leg +652 bp, hedge +21 bp, funding +8.6 bp per trade.
- Oracle-marked hedge (no basis; descriptive upper bound): 16 trades, +1,066 bp (t 1.54).
- Second source: Binance close / multiplier against the dYdX oracle at entry, median 11.5 bp, p90 67.8 bp (31 entries).
- Not checked: the mid is not an executable price; candles carry no spread or depth. The entry filter only requires one
  trade in the hour.

## T3, funding (bp per hour, day clusters)
W minus N -0.01 (t -0.74); |W| minus |N| -0.03 (t -1.35); means 0.103 in W, 0.117 in N. NULL: funding does not run
extreme in the vote window.

## Capacity (2x entries)
Stake cap = min(10% of the entry hour's USD volume, 5% of open interest): median 39 USD, p75 207 USD; 1 of 10 entries
takes 2,300 USD (about 2k EUR), none takes 58,000 USD. Median open interest 3,647 USD, median entry-hour volume 13,780
USD.

## Costs, hurdles, trials
Costs at 1x/2x/3x above (dYdX tier-1 taker 5 bp read live from the fee-tier params, sha256 f2428e38; hedge 4.5 bp).
Cash 1.13 bp/day is netted in the excess column. 22 trials in R876; read against `registry.program_trials()`: a t of
1.16 on 7 clusters is far from any program-wide bar.

## Forecasts
F478 (mean W gap negative, p 0.55): 0. F479 (T2 PASS at 2x, p 0.15): 0. F480 (|funding| W > N, p 0.40): 0. Resolved by
F481-F483.
