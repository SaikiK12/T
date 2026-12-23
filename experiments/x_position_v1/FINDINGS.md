# FINDINGS: x_position_v1 (R926), does Kraken's long/short account count predict the carry gap D and pick CARRY_KHL's side? (H-POSITION, K35)

PREREG `dc13cd9c` frozen in b065772a6 after the power step and before any statistic linking positioning at t to D
after t; forecasts F938-F941 in the same commit. Seen data only: funding rows with `hour` and `settle_ms` both before
2026-10-01 (pyarrow filters), R862's Kraken analytics panel (buckets ending by the cut). Run once:
`scripts/run_x_position.py run` -> `results/summary.json`, `panel.csv`, `daily.csv`, `trades.csv`. Post hoc (labelled):
`scripts/x_position_posthoc.py` -> `results/posthoc.json`. Power: `power.json`. Probe: `probe/probe.json`.

## Verdict
- **T1, prediction (decisive at gate 0): PASS by the frozen rule, narrowly and not robustly.** Next-week D on the log
  long/short account ratio at the week's end, with D's trailing 14-day mean, coin FE and week clusters: **-3.04 bp/day
  per log point (SE 1.48, t -2.05)**, that is **-0.98 bp/day per within-coin sd** (sd 0.322; SE 0.48). The sign is
  K35's: more long accounts than usual, lower D next week. 4,016 coin-weeks, 106 coins, 38 weeks.
  - The level form is fragile: with week FE t -1.81, with D's last 7 days and last day as controls -1.79 (t -1.26),
    clustered by coin t -1.47; first half -2.99 (t -1.28), second half -4.32 (t -2.26). Raw D -7.89 (t -2.18).
  - The deviation from the coin's own 90-day norm (z, the side rule's signal, label T1d) is robust: **-1.51 bp/day per
    sd of z (t -6.11)**. Post hoc it survives D's recent path (-1.11, t -4.95), week FE (-1.36, t -5.34), both
    (-0.90, t -3.90) and coin clusters (t -3.66). Positioning carries information about next week's gap that D's own
    recent values do not.
- **T2, money (label): the side rule loses.** Skipping R275's entries where positioning disagrees with the trailing sign
  (s x z >= 1) earns **-0.31 bp/day at 2x against R275's book on the same 273 days (SE 0.21, t -1.44)**. No variant,
  cost or window is positive. Flagged entries lose more in their first week but earn more over their life.
- **T3, forward (decisive for money): open.** Read once on or after 2027-06-30T01:00Z. MDE80 0.58 bp/day; the gate-0
  point estimate is -0.31.
- **Why the rule cannot help** (post hoc P2): positioning moves next week's D by about 0.9-1.5 bp/day per sd of z
  (2.45 bp/day on average on the flagged entries), while R275 enters gaps whose trailing mean is about 23-27 bp/day. On
  none of the 180 seen entries does the predicted move exceed the entry gap. A disagreeing positioning reading does not
  mean that the gap is about to flip.

## T1 cells (bp/day of D per log point unless stated; week-clustered CR1 with coin FE)
| cell | b_x | SE | t | n / clusters |
|---|---|---|---|---|
| **T1 primary (winsorized D, c14)** | **-3.04** | 1.48 | **-2.05** | 4,016 / 38 |
| T1a raw D | -7.89 | 3.62 | -2.18 | 4,016 / 38 |
| T1b coin + week FE | -2.62 | 1.45 | -1.81 | 4,016 / 38 |
| T1c + c7, c1 (D's last week and day) | -1.79 | 1.42 | -1.26 | 4,016 / 38 |
| T1d z instead of lsr (per sd of z) | -1.51 | 0.25 | -6.11 | 4,009 / 38 |
| T1e decisions before 2026-06-01 | -2.99 | 2.34 | -1.28 | 2,214 / 21 |
| T1e decisions from 2026-06-01 | -4.32 | 1.91 | -2.26 | 1,802 / 17 |
| T1f clustered by coin | -3.04 | 2.06 | -1.47 | 4,016 / 106 |
| post hoc P1a z + c7, c1 | -1.11 | 0.23 | -4.95 | 4,009 / 38 |
| post hoc P1b z, coin + week FE | -1.36 | 0.25 | -5.34 | 4,009 / 38 |
| post hoc P1c z + c7, c1, coin + week FE | -0.90 | 0.23 | -3.90 | 4,009 / 38 |
| post hoc P1d z clustered by coin | -1.51 | 0.41 | -3.66 | 4,009 / 106 |

- The control c14 has slope 0.25 (t 5.2) in the primary; with c7 and c1 in, c1 takes most of the persistence (0.12,
  t 3.9). The level of lsr partly stands in for D's last days; z does not.

## T2 cells (bp/day of book capital, 2 legs x 20 slots; same days 2025-12-31..2026-09-29; week-clustered t)
| book | 1x (7 bp) | 2x (14 bp) | 3x (21 bp) | 18 bp (R510's Kraken) | trades |
|---|---|---|---|---|---|
| R275 (r275) | 6.21 (t 7.06) | 5.75 (t 6.48) | 5.29 (t 5.89) | 5.49 (t 6.14) | 180 |
| skip1 (primary, s x z >= 1) | 5.92 | 5.44 | 4.97 | 5.17 | 186 |
| flip1 (swap legs, hold 7 days) | 5.91 | 5.41 | 4.91 | 5.12 | 195 |
| skip05 (s x z >= 0.5) | 6.02 | 5.56 | 5.10 | 5.30 | 179 |

| rule minus R275 | 1x | 2x | 3x | 18 bp | 2026 at 2x | 2026-07..09 at 2x |
|---|---|---|---|---|---|---|
| skip1 | -0.29 (t -1.37) | **-0.31 (t -1.44)** | -0.32 (t -1.52) | -0.32 (t -1.49) | -0.31 (t -1.44) | -0.22 (t -0.83) |
| flip1 | -0.31 (t -0.70) | -0.34 (t -0.79) | -0.38 (t -0.88) | -0.37 (t -0.84) | -0.35 (t -0.79) | -0.45 (t -1.32) |
| skip05 | -0.19 (t -0.68) | -0.19 (t -0.67) | -0.19 (t -0.66) | -0.19 (t -0.66) | -0.19 (t -0.67) | -0.57 (t -1.49) |

- All four books keep their 20 slots full every day, so the net per deployed capital-day equals the book figure
  (R275 5.75, skip1 5.44 at 2x).
- Hurdles: cash 1.13 bp/day and the stake bar 1.52 bp/day. Every book clears both on seen data, as R275 already did
  (R508, R877, R923); the question here is only the difference, and it is negative.

## Entry losses (the first 7 days of each trade, bp of the pair's capital, entry legs included)
| book, 2x | mean first-7-day net | t (entry weeks) | share negative | whole-trade net |
|---|---|---|---|---|
| R275 | +60.4 | 3.29 | 42.8% | +174.5 |
| skip1 | +55.9 | 3.71 | 41.4% | +159.8 |
| flip1 | +46.0 | 2.90 | 45.1% | +151.4 |
| skip05 | +60.7 | 3.44 | 41.9% | +169.6 |

R275's own 180 entries split by the flag at entry (2x):
| R275 entries | trades | first-7-day net | whole-trade net | D's 7-day mean against the entry side |
|---|---|---|---|---|
| flagged (s x z >= 1) | 14 | +37.1 | +291.6 | 14.3% |
| unflagged | 166 | +62.4 | +164.6 | 28.9% |
| flagged at s x z >= 0.5 | 27 | +12.2 | +142.1 | 25.9% |
| flagged minus unflagged | | -25.3 (week t -0.53) | +127.0 (t 0.89) | -14.6 points |

- The flagged entries start slightly worse, as K35 predicted (F941), but they flip less often and earn more over their
  life. Skipping them gives up that carry, and the next widest candidate that takes the slot earns less.
- Post hoc P2: the trailing gap at entry, signed by the side, is 23.1 bp/day on flagged entries (median 18.9) and 26.9
  on the others. Positioning's predicted move (T1d slope x z, signed) is -2.45 bp/day on flagged entries. The
  realized change from the trailing gap to the next 7 days is +1.5 bp/day (t 0.10) on flagged entries and -4.3
  (t -0.91) on the others.

## Data checks
- **Positioning timing:** the daily long-short-info bucket at day d equals the hourly bucket at d + 23 h on 4 coins x
  304 days (100%). The value used at decision instant d is the bucket [d - 1 day, d), so it is complete at d.
- **Endpoint history (T3 feasibility, `probe/probe.json`):** 4 GETs on 2026-12-23, each `to` before 2026-10-01. Daily
  history is served from 2023-05-31, hourly from at least 2025-06-01. 87 of 87 re-served daily buckets (BTC 2023-05/06,
  SOL and BTC 2026-09) are identical to R862's stored values. Positioning for the forward window can therefore be
  fetched at the read, and no recorder was written. The residual risk is a policy change at Kraken before mid-2027.
- **Second source:** none independent exists for Kraken's account counts. The re-fetch is the same endpoint, so it
  shows stability, not correctness. Kraken funding has no second source in the pool (R895). HL was checked by
  R893/R894.
- **Funding filter:** `hour` and `settle_ms` both < 2026-10-01 in pyarrow. The xfund book uses `settle_ms` as the
  settlement time. Parity of PosBook in R275 mode with `lab.xfund.Book`: identical gross and legs on all 273 days.
- **Universe:** 106 of R508's 111 coins have analytics. ACE, PEOPLE, PIXEL, PNUT and USUAL do not (the analytics
  universe is the 2026-12-21 listing, so it is survivor-only), and they follow R275 in every book.
- Not checked: whether account counts include Kraken's non-EEA clients (the "captive EEA" reading is K35's, not
  measured); the size of each account (counts, not notional).

## Costs, hurdles, trials
- Costs at 7/14/21 bp per leg-side and 18 bp (R510's measured Kraken cost on every leg) are in the tables. For the
  owner in EUR, the hurdle is the Livret A at 1.70%/yr tax-free (about 0.47 bp/day) against a carry taxed at 31.4%
  (EURBASE). None of this changes the sign of the difference.
- Trials: 37 frozen (T1 8, T2 24, T3 5) plus 6 post hoc = 43. `registry.program_trials()` was 9,787,526 before this
  row. A t of -2.05 is not a discovery against that count. The robust z form (t -6.1) is a label, chosen in the PREREG
  as the side rule's signal, not as T1's decisive cell.

## Forecasts (F938-F941, written at the freeze)
- F938 T1 PASS (p 0.25): **1**. F939 skip1 minus R275 > 0 at 2x (p 0.45): **0**. F941 flagged entries' first-7-day
  net below the unflagged (p 0.55): **1** (-25.3 bp, t -0.53). F940 T3 PASS (p 0.07): open until the read.
- The block has no id left for resolve rows. The orchestrator should write them (outcomes above).

## What it implies
- **Positioning is a real but small predictor of the gap.** A one-sd unusual swing in Kraken's long/short head count
  moves next week's Kraken-minus-HL funding by about 1-1.5 bp/day, in K35's direction (M1316). It is worth keeping as a
  state gauge for the carry, next to the trailing mean.
- **It does not pick the side.** R275 already enters only wide gaps, about ten times larger than what positioning
  predicts. A disagreeing reading flags slow starts, not flips. Keep R275's trailing 14-day mean for the side
  (M1317 NULL at gate 0, forward read pending).
- **Forward:** `forward-fetch` then `forward` on or after 2027-06-30T01:00Z (commands in the handoff). The forward
  needs R509's root to survive (SHORTSEL's question 1).
