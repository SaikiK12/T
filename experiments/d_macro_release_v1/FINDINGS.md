# FINDINGS: d_macro_release_v1 (R750). Continuation or reversal after US CPI, payrolls and FOMC releases

**Verdict: PARTIAL on both trials by the frozen rule (no PASS; gross |t| 1.33 is above the NULL bar of 1.0).** In
plain terms: no tradable edge. T1 (continuation) earns +27.4 bp gross per event in 2024-2026 (t 1.33), +3.4 bp at
2x cost (t 0.17). The same rule lost -28.6 bp gross (t -1.04) in 2021-2023. 95% of its net sum is 2024, and 47% is
one FOMC (2024-03-20).

- **Registry row:** R750 (trials: 2, program trials: 9,785,966 after this round, from
  `lab.registry.program_trials('registry/rounds.csv')`)
- **Reproduce:** prereg sha 606247403e9253ed2ea98c143582c6a5189b7014950eade3569eafa25ede3905 (frozen in commit
  cb829ee11, before the run); runner `scripts/run_d_macro_release.py` at that commit; data: klines record
  `docs/provenance/klines_1m_xasset.json` (combined 78070e7e…), calendar `data/macro_calendar/releases.csv` sha256
  57cc1ffc…, both checked file by file before and after the run. One run on 2026-12-21 (`results/.read_started`).
- **Outputs:** `results/summary.json`, `results/events.csv` (561 event-coin rows), `results/placebo.csv`,
  `results/run.log`.

## Verdict table (verdict sample 2024-01-01..2026-11-30, 91 events)

| Condition (frozen) | T1 continuation | T2 reversal |
|---|---|---|
| Mean net at 2x > 0 | +3.4 bp: yes | -51.4 bp: no |
| Plain t at 2x ≥ 2.0 | 0.17: no | -2.50: no |
| Stationary-bootstrap t at 2x ≥ 2.0 | 0.16: no | -2.48: no |
| Event-minus-placebo t ≥ 1.5 | 0.88: no | -0.88: no |
| Net 1x without the largest event > 0 | +8.3 bp: yes | -45.1 bp: no |
| PASS? | no | no |
| Gross \|t\| < 1.0 (NULL)? | 1.33: no | 1.33: no |
| **Verdict** | **PARTIAL** | **PARTIAL** |

T1 and T2 are mirror images by construction (the same prices, opposite sides), so the one number that matters is
T1's gross mean: +27.4 bp, t 1.33. T2's PARTIAL is a loss, not a weak gain.

## Numbers

**Events per year:** 2021 32, 2022 32, 2023 32 (discovery); 2024 32, 2025 30, 2026 29 (verdict). 34 CPI, 34 NFP,
23 FOMC in the verdict sample; 36, 36, 24 in discovery. One coin-event had r0 = 0 and did not trade.

### Per event, both samples (bp of stake; t is event-level)

| Sample | Trial | Gross (t) | Net 1x (t) | Net 2x (t; boot t; boot p) | Net 3x (t) | Placebo gross | Event − placebo (t, n) |
|---|---|---|---|---|---|---|---|
| Verdict 2024-26 | T1 | +27.4 (1.33) | +15.4 (0.75) | +3.4 (0.17; 0.16; 0.42) | -8.6 (-0.42) | +7.2 (t 0.53, 167 days) | +19.8 (0.88, 91) |
| Verdict 2024-26 | T2 | -27.4 (-1.33) | -39.4 (-1.92) | -51.4 (-2.50; -2.48; 0.99) | -63.4 (-3.09) | -7.2 | -19.8 (-0.88, 91) |
| Discovery 2021-23 | T1 | -28.6 (-1.04) | -40.6 (-1.48) | -52.6 (-1.92; -1.99; 0.98) | -64.6 (-2.35) | -9.2 (t -0.70, 175 days) | -17.7 (-0.54, 96) |
| Discovery 2021-23 | T2 | +28.6 (1.04) | +16.6 (0.60) | +4.6 (0.17; 0.17; 0.45) | -7.4 (-0.27) | +9.2 | +17.7 (0.54, 96) |

Boot p is the share of 10,000 stationary-bootstrap means at or below zero. **The sign flips between the two samples.**
Continuation lost in 2021-2023 and won in 2024-2026, each at about |t| 1. That is what noise looks like.

### Yield line (net bp per day of stake, overlay on idle capital; cash 1.13, bar 1.52)

| Sample | Trial | 1x | 2x | 3x |
|---|---|---|---|---|
| Verdict (1,065 days) | T1 | +1.32 | +0.29 | -0.74 |
| Verdict | T2 | -3.37 | -4.39 | -5.42 |
| Discovery (1,095 days) | T1 | -3.56 | -4.61 | -5.66 |
| Discovery | T2 | +1.45 | +0.40 | -0.65 |

T1's +1.32 bp a day at 1x in the verdict sample would lift cash (1.13) to 2.45, above the 1.52 bar, **if it were
real**. Its t is 0.75, the same rule paid -3.56 a day in the three years before, and at 2x it is +0.29. It does not
count.

### By year (T1, net 1x; T2 is the mirror minus twice the cost)

| Year | Events | Net sum (bp) | Mean (bp) |
|---|---|---|---|
| 2021 | 32 | -1,225 | -38.3 |
| 2022 | 32 | -2,799 | -87.5 |
| 2023 | 32 | +130 | +4.1 |
| 2024 | 32 | +1,335 | +41.7 |
| 2025 | 30 | -68 | -2.3 |
| 2026 | 29 | +134 | +4.6 |

Best year's share of T1's verdict-sample net sum: **0.95** (2024). Discovery T2: 2022 holds 128% of its net sum.

### Largest event, skew, tails (verdict sample, net 1x)

| | T1 | T2 |
|---|---|---|
| Best event | +653 bp, FOMC 2024-03-20 18:00 UTC | +478 bp, NFP 2024-09-06 |
| Its share of the net sum | 0.47 | (net sum negative) |
| Mean without it | +8.3 bp | -45.1 bp |
| Worst event | -502 bp, NFP 2024-09-06 | -677 bp, FOMC 2024-03-20 |
| Skew | +0.49 | -0.49 |
| Share of events with net > 0 | 0.53 | 0.42 |

Discovery: T1 worst -1,430 bp (FOMC 2022-06-15), skew -1.63; T2 best +1,406 bp, 88% of its net sum.

Hand check of the largest event (BTC, from the raw parquet): r0 = +103.6 bp (open 18:00, close 18:14), entry open
18:16, exit open 22:16, +533.8 bp. ETH +561.0, SOL +900.4. Mean 665.0 - 12 = 653.0 bp, as reported.

### By event type (net 1x, mean bp and t; an event counts in each type it holds)

| Sample | Trial | CPI | NFP | FOMC |
|---|---|---|---|---|
| Verdict | T1 | +9.5 (0.30, 34) | -15.1 (-0.44, 34) | +69.2 (1.67, 23) |
| Verdict | T2 | -33.5 (-1.05) | -8.9 (-0.26) | -93.2 (-2.25) |
| Discovery | T1 | -47.7 (-1.29, 36) | -50.4 (-1.34, 36) | -15.0 (-0.19, 24) |
| Discovery | T2 | +23.7 (0.64) | +26.4 (0.70) | -9.0 (-0.12) |

The FOMC continuation of 2024-2026 (+69 bp, t 1.67, 23 events) was -15 bp in 2021-2023. Reported, not decided on.

### By coin and leave one coin out (verdict sample, T1, net 1x)

| Coin | Coin alone: mean (t) | Without this coin: mean (t) |
|---|---|---|
| BTCUSDT | -1.8 (-0.10), 91 events | +23.9 (1.05) |
| ETHUSDT | +27.8 (1.18), 91 | +9.4 (0.44) |
| SOLUSDT | +20.4 (0.75), 90 | +13.0 (0.67) |

BTC, the most liquid coin, shows nothing. Discovery T1 is negative for each coin (-34 to -45 bp).

### Secondary horizons (gross per event, t)

| Sample | Horizon | T1 gross (t) | T1 net 2x |
|---|---|---|---|
| Verdict | 60 min | +2.3 (0.24) | -21.7 |
| Verdict | 4 h (primary) | +27.4 (1.33) | +3.4 |
| Verdict | 24 h | +42.9 (1.23) | +18.9 |
| Discovery | 60 min | -16.6 (-1.12) | -40.6 |
| Discovery | 4 h | -28.6 (-1.04) | -52.6 |
| Discovery | 24 h | +8.6 (0.18) | -15.4 |

In the first hour after entry there is no continuation in either sample (+2.3 and -16.6 bp).

### First passage (CLAUDE.md rule 17: target 2|r0|, stop |r0|, 4 h time exit, net 1x)

| Sample | Trial | Legs (target / stop / time) | Target share of resolved | Driftless 1/3 | Cost break-even (mean) | Event net 1x (t) |
|---|---|---|---|---|---|---|
| Verdict | T1 | 272 (76 / 152 / 44) | 0.333 | 0.333 | 0.567 | +0.6 (0.06) |
| Verdict | T2 | 272 (71 / 172 / 29) | 0.292 | 0.333 | 0.556 | -22.3 (-2.39) |
| Discovery | T1 | 288 (71 / 158 / 59) | 0.310 | 0.333 | 0.783 | -19.0 (-1.20) |
| Discovery | T2 | 288 (72 / 159 / 57) | 0.312 | 0.333 | 0.779 | -5.1 (-0.31) |
| Placebo, verdict | T1 | 498 (142 / 346 / 10) | 0.291 | 0.333 | 1.115 | -13.3 (-4.36) |

The target share of resolved legs is exactly the driftless 1/3 for T1 in the verdict sample. A trade needs about 0.57
to break even after costs. The convex shape adds nothing: the exits create no edge, as rule 17 says.

## Cost sensitivity
At 1x (12 bp a round trip) T1's verdict mean is +15.4 bp (t 0.75); at 2x +3.4 (t 0.17); at 3x -8.6 (t -0.42). The
slippage of 1 bp a side is an assumption. Spreads at release minutes widen 2.5-2.8 times (Mercik and
Bedowska-Sojka, cited in the PREREG). At t0+16 they are probably narrower, but nothing here measured them.

## What could invalidate this, and what it does not show
- **Noise, most likely.** The sign flips between the samples at about |t| 1, and one year (2024) and one event
  carry the positive half. A real 27 bp effect would show as about t 1.3 with 91 events (event sd about 196 bp), so
  this run can neither confirm one nor rule it out. It makes the large effects the frozen rule could have found
  unlikely: 60 bp gross is 1.6 standard errors above the observed +27.4.
- **Clock errors.** CPI and NFP times are ALFRED first-vintage dates at an assumed 08:30 ET. The 47 releases of
  2025-2026 match the BLS iCalendar; 2021-2024 were not cross-checked against a second source. A wrong date makes r0
  measure noise, which biases towards zero.
- **Fill prices.** Entry and exit use the 1m open (first trade of the minute), not a quote. A taker pays the half
  spread on top, which the 1 bp slippage assumes small.
- **Placebo days** include holidays (for example 2021-01-01 for the 2021-01-08 payrolls), when crypto is quieter.
  This makes the placebo a weaker control, not a biased one: the difference t is 0.88 either way.
- **Not shown:** surprise-signed versions (the lab holds no consensus forecasts), the first seconds or minutes after
  the release, the FOMC press conference at 14:30 ET as its own clock, maker entries, other coins, the EIA branch of
  M290.
- **Post hoc, descriptive only** (computed after the run from `results/events.csv`, not decided on): in 159 of 187
  events the three coins' r0 share a sign; BTC's median |r0| is 40 bp in 2024-2026 against 13 bp on the placebo
  days. The BTC 4 h return sd is 174 bp on event days against 148 on placebo days, about 1.2x, inside the PREREG's
  power range.

## Program and gate
Gate 0 (archive, seen windows; the verdict sample holds the spent holdout). Two trials, read against program trials
9,785,966. A PARTIAL here has no forward lane attached and earns nothing toward money. Forecasts: F230 (P(PASS of
either) 0.03) resolves 0, and F231 (P(both NULL) 0.6) resolves 0 (both PARTIAL).

## Next
- **This rung closes:** a 16-minute-delayed taker on BTC/ETH/SOL, 4 h hold, unsigned by surprise. A changed idea is
  a new lane id. Re-cutting this one by type, coin or year is not allowed.
- The only post-hoc pattern (FOMC continuation, +69 bp at t 1.67 in 2024-2026, -15 bp in 2021-2023) is not worth a
  lane on this data. If anyone tests it, it has to be a forward lane on the eight 2027 FOMC statements
  (`data/macro_calendar/releases.csv` holds them), with its own power. Eight events cannot reach t 2 at 24 bp of cost
  unless the effect exceeds about 160 bp (event sd about 196 bp), so I do not propose it.
- M290's open rungs are the ones the PREREG names: a surprise-signed rule (needs consensus data), a seconds clock in
  the first minutes (needs aggTrades), and maker entry. None is cheap.

## Note 2026-12-21 (after review v1): a forward monitor was attached after all
- Two lines above are no longer true: "A PARTIAL here has no forward lane attached" (section Program and gate) and
  "This rung closes" (section Next). They were written before the campaign's forward step. That step's rule gives a
  forward lane to any trial that PASSED or ended PARTIAL with a positive 2x net. T1 qualifies (+3.4 bp at 2x, t 0.17).
- The forward lane is exploratory and cannot decide anything at its power. R753 (`experiments/d_macro_release_fwd`)
  was registered first and superseded the same day, before its first event, by R754
  ([`d_macro_release_fwd_v2`](../d_macro_release_fwd_v2/PREREG.md)), whose runner fixes failure paths found in
  R753's. R754 records T1 unchanged on the 32 CPI, NFP and FOMC releases of 2027 (2027-01-08..2027-12-10) and reads
  once on 2027-12-20 (expected gross t 0.79 at this lane's 27.4 bp).
- What still holds: this lane earns nothing toward money, and the verdict is unchanged (PARTIAL, no edge on this
  data). Re-cutting this lane by type, coin or year is still not allowed. R754 can show a large effect or the sign
  in one year. A PASS there buys a confirmatory lane, not money.
