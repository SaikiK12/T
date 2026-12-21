# FINDINGS: d_event_vol_v1 (R751). The Deribit one-day straddle on US CPI, payrolls and FOMC days

**Verdict: NULL on both trials by the frozen rule.** Gross per event +3.8 bp for the short straddle (T1, t 0.18),
-3.8 bp for the long (T2). The market already marks event days up: event-day IV is 7.5 vol points above other days
for BTC (46.0% against 38.5%) and 7.2 for ETH (63.5% against 56.3%). Against the realized move that mark-up is about
fair. Net of the measured cost, both trials lose at every multiple. The by-product is a measured cost: a BTC one-day
ATM straddle opened by a taker costs about 8 bp of spot, ETH about 10 bp, half of the 16 bp the lab had assumed
since O3b.

- **Registry row:** R751 (trials: 2, program trials: 9,785,968 after this round, from
  `lab.registry.program_trials('registry/rounds.csv')`)
- **Reproduce:** prereg sha d1215d4e784a6b673347dc6f21b9c2f10fa605c6aa9ad745fc169b3c4a9a1a88 (frozen in commit
  5f7ee9093, before the run); runner `scripts/run_d_event_vol.py` at that commit; data checked file by file against
  `docs/provenance/deribit_windows.json`, `klines_1h_xasset.json` and `macro_calendar.json` before and after the run.
  One run on 2026-12-21 (`results/.read_started`), 7 s.
- **Outputs:** `results/summary.json`, `results/days.csv` (1,473 coin-days with IV, premium, move, cost parts, event
  flags and the events each day controls), `results/run.log`.

## Verdict table (2024-11-21..2026-11-29, 62 event days, both coins on every one)

| Condition (frozen) | T1 short straddle | T2 long straddle |
|---|---|---|
| Mean net at 2x > 0 | -14.1 bp: no | -21.7 bp: no |
| Plain t at 2x ≥ 2.0 | -0.66: no | -1.03: no |
| Stationary-bootstrap t at 2x ≥ 2.0 | -0.82 (p 0.79): no | -1.27 (p 0.90): no |
| Contrast t ≥ 1.5 | 0.26 (+6.2 bp): no | -0.26 (-6.2 bp): no |
| Net 1x without the largest event > 0 | -9.8 bp: no | -24.3 bp: no |
| PASS? | no | no |
| Gross \|t\| < 1.0 (NULL)? | 0.18: yes | 0.18: yes |
| **Verdict** | **NULL** | **NULL** |

## Numbers

### Days, premium, move and cost by coin and year (bp of spot; IV in %)

| Coin | Year | Days | Events | Control days | Event IV | Other IV | Event premium | Event move | Event move/premium | Other move/premium | Half-spread | Fees | Delivery (mean) | Cost 1x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 2024 (from 11-21) | 41 | 3 | 8 | 58.5 | 48.0 | 234.0 | 207.8 | 0.89 | 0.83 | 2.11 | 6.0 | 0.22 | 8.33 |
| BTC | 2025 | 365 | 30 | 124 | 48.6 | 38.5 | 194.2 | 147.0 | 0.76 | 1.01 | 1.39 | 6.0 | 0.21 | 7.60 |
| BTC | 2026 (to 11-29) | 333 | 29 | 97 | 42.1 | 37.4 | 168.5 | 151.3 | 0.90 | 0.99 | 1.93 | 6.0 | 0.21 | 8.13 |
| ETH | 2024 | 41 | 3 | 8 | 69.1 | 64.3 | 276.4 | 435.3 | 1.57 | 0.93 | 5.05 | 6.0 | 0.22 | 11.27 |
| ETH | 2025 | 363 | 30 | 124 | 72.3 | 61.8 | 288.9 | 292.3 | 1.01 | 1.07 | 3.61 | 6.0 | 0.21 | 9.82 |
| ETH | 2026 | 330 | 29 | 96 | 53.8 | 49.1 | 215.2 | 247.7 | 1.15 | 0.99 | 4.20 | 6.0 | 0.21 | 10.41 |

"Control days" counts distinct days that serve as a control in that year (341 BTC and 340 ETH control links in
all). Over the whole window: BTC event days premium 184.1 bp against a move of 151.9 (other days 154.1 against
152.4); ETH event days 253.8 against 278.3 (other days 225.0 against 231.6).

**Cost, measured.** Half-spread from signed screen trades, in vol points (half of the daily buy-minus-sell IV, mean
over days): BTC 0.53 (2024, 41 days), 0.35 (2025, 365), 0.48 (2026, 333); ETH 1.26, 0.90, 1.05. In bp of spot per
straddle: BTC 1.4-2.1, ETH 3.6-5.1. A second measure, the amount-weighted signed (price − mark price) per leg,
gives BTC 1.1-1.3 bp a leg (2.2-2.5 a straddle) and ETH 2.2-2.9 (4.3-5.7 a straddle), in line. The fee is 3 bp a
leg on every day: the 12.5% cap never binds for an ATM one-day straddle (it binds only under a leg price of 24 bp; the legs here are worth about 75-225 bp). Delivery cost
1.5 bp on the six Thursday events (Friday expiry) and is 0 on daily expiries. **1x cost: BTC about 8 bp, ETH about
10 bp.**

### Per event (bp of stake, mean over BTC and ETH; t is event-level)

| Trial | Gross (t) | Net 1x (t) | Net 2x (t; boot t; boot p) | Net 3x (t) | Contrast (t, n) |
|---|---|---|---|---|---|
| T1 short | +3.8 (0.18) | -5.1 (-0.24) | -14.1 (-0.66; -0.82; 0.79) | -23.1 (-1.09) | +6.2 (0.26, 62) |
| T2 long | -3.8 (-0.18) | -12.8 (-0.60) | -21.7 (-1.03; -1.27; 0.90) | -30.7 (-1.45) | -6.2 (-0.26, 62) |

Boot p is the share of 10,000 stationary-bootstrap means at or below zero.

### Yield line (net bp per day of stake over 739 days; cash 1.13, bar 1.52)

| Trial | 1x | 2x | 3x |
|---|---|---|---|
| T1 short | -0.43 | -1.18 | -1.93 |
| T2 long | -1.07 | -1.82 | -2.58 |

Both trials cut the stake's return below cash at every multiple. Neither comes near the bar.

### By year (net 1x)

| Year | Events | T1 sum (mean) | T2 sum (mean) |
|---|---|---|---|
| 2024 | 3 | -228 (-75.9) | +170 (+56.8) |
| 2025 | 30 | +396 (+13.2) | -921 (-30.7) |
| 2026 | 29 | -487 (-16.8) | -42 (-1.4) |

Both net sums are negative (T1 -318 bp, T2 -793 bp), so the best year's share is not defined. 2025 is the only
positive year for T1 and alone would give +13 bp an event at 1x.

### Largest event, tails (net 1x)

| | T1 short | T2 long |
|---|---|---|
| Best event | +280 bp, CPI 2025-03-12 | +690 bp, NFP 2025-11-20 |
| Mean without it | -9.8 bp | -24.3 bp |
| Worst event | -710 bp, NFP 2025-11-20 | -297 bp, CPI 2025-03-12 |
| Skew | -1.46 | +1.46 |
| Share of events with net > 0 | 0.60 | 0.37 |

The short straddle wins 60% of events and loses the whole sample's gain on one: 2025-11-20 (the delayed September
payrolls, a Thursday with a Friday expiry), when BTC moved 895 bp and ETH 1,018 bp against premiums of 213 and 301.
The long straddle's best day is the same day; it loses on most others.

Hand check of the best T1 event from the raw files: BTC 2025-03-12, 108 trades of BTC-13MAR25 within ±2% of index
in 08:00-10:00, 87.6 BTC, amount-weighted IV 76.50%, premium 305.88 bp; Binance close at 10:00 82,624.6, at 08:00
next day 83,118.5, move 59.60 bp. These match `results/days.csv`.

### By event type (net 1x, mean bp and t)

| Trial | CPI (23) | NFP (23) | FOMC (16) |
|---|---|---|---|
| T1 short | -18.1 (-0.55) | +17.2 (0.43) | -18.6 (-0.51) |
| T2 long | +0.1 (0.00) | -35.2 (-0.88) | +1.0 (0.03) |

No type is near significance.

### By coin (each coin alone; post hoc, not decided on)

| Coin | T1 gross (t) | T1 net 1x (t) | T2 net 1x (t) | Contrast (move − premium) event minus controls (t) |
|---|---|---|---|---|
| BTC | +32.2 (1.78) | +24.4 (1.35) | -40.0 (-2.22) | -31.1 (-1.61) |
| ETH | -24.5 (-0.90) | -34.6 (-1.27) | +14.4 (0.53) | +18.6 (0.59) |

The two coins pull in opposite directions and cancel. BTC event straddles look rich: event IV is up 19% on other
days while BTC's event-day move is the same as on other days (152 bp). ETH event days move 20% more than other days,
and the IV mark-up roughly covers it. The BTC column is the only pattern in the run; it was not a trial, its t is
1.78 at 62 events, and it rests on one coin of two chosen before the data. The per-coin contrast is a post-hoc
computation from `results/days.csv`.

## Cost sensitivity
At 1x (8-10 bp a straddle) T1 is -5.1 bp an event; at 2x -14.1; at 3x -23.1. The gross is +3.8 bp, below even the
1x cost. A taker who could open at mid would earn +3.8 bp an event with t 0.18, so no execution improvement creates
an edge here.

## What could invalidate this, and what it does not show
- **The proxy settlement.** Deribit settles on a 30-minute index average before 08:00, not the Binance 08:00 close.
  The difference is a few bp on most days. It is noise, the same for event and control days, and cannot create or
  hide 60 bp.
- **The IV proxy.** Amount-weighted trade IV from 08:00-10:00 is not a quote at 10:00. On event days, IV may keep
  rising into the release, so a later entry could be dearer (good for T1) or cheaper. Not tested.
- **Hold to expiry only.** The long straddle cannot be closed after the release (no marks after 11:00 on disk),
  so the variant that sells the straddle back after the release spike is not measured.
- **Small sample.** 62 events give a standard error of about 21 bp on the event mean. Effects under about 40 bp are
  invisible. The power table in the PREREG said so. The run rules out the large effects the lane could find: a 60 bp
  mispricing in either direction lies about 2.7 standard errors from the observed +3.8.
- **Gate.** The window overlaps O3b's and O7's weekday reads. The event split was never read before, but this is
  gate 0.

## Program and gate
Gate 0. Two trials, read against program trials 9,785,968. A NULL earns nothing toward money and no forward lane.
Forecasts: F234 (P(PASS of either) 0.02) resolves 0; F235 (P(both NULL) 0.55) resolves 1.

## Next
- **This rung closes:** the hold-to-expiry one-day ATM straddle on US release days, BTC and ETH, taker entry at 10:00
  UTC. A changed idea is a new lane id; re-cutting this one by coin or type is not allowed.
- **The BTC-only pattern** (short event straddle +24 bp at 1x, t 1.35; event IV up 19% with no extra move) is post
  hoc. If anyone tests it, it has to be forward on the 2027 releases (`data/macro_calendar/releases.csv` holds the
  FOMC dates; the 2027 CPI and NFP dates still need adding). About 30 events a year at an event sd near 145 bp
  (BTC alone) give a standard error of 26 bp, so one year cannot confirm 24 bp. I do not propose it as a lane.
- **The measured cost is the reusable result.** A BTC one-day ATM straddle costs a taker about 8 bp (1.4-2.1 bp
  half-spread plus 6 bp fees), ETH about 10 bp, not the 16 bp the lab used since O3b. Any later one-day option lane
  should price at these numbers, and at 2x for safety.
- Open rungs with new data needs: an entry just before the release (needs 12:00-19:00 trades), an exit after the
  release spike (needs marks), SOL and USDC linear daily options.

## Note 2026-12-21 (after review v1): the measured cost is a lower bound
- The 8-10 bp a straddle (6 bp of taker fees plus a half-spread from the amount-weighted buy IV minus sell IV of
  screen trades; the price-minus-mark check agrees) comes from trades that takers chose to make. They mix strikes
  within ±2% of the money and two hours of IV drift. A rule that must buy or sell at 10:00 every day pays the quoted
  spread at that time, which is probably wider.
- Carry it forward as a **lower bound** on a fixed-clock taker's cost. Any later one-day option lane that reuses it
  (including the summary's rank-1 next campaign, the weekday straddle) should decide at **2x and 3x** of this cost,
  not 1x, until a quote recorder measures the 10:00 bid/ask.
