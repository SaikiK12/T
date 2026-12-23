# FINDINGS: hd_hedgedemand_v1 (R862), gate 0, NULL

Spec: `PREREG.md` (sha256 f26f5d18d5ec..., frozen in d99eca46b before any statistic). Code `scripts/hedge_demand.py`,
tests `tests/test_hedge_demand.py`. Outputs `docs/reviews/hedge_demand_20261223/` (summary.json, fm.csv,
event_study.csv, placebo.csv, compression_held.csv, dispersion.csv, coin_map.csv, events.csv, supply_check.csv,
sens_ratio4/). Panels `data/hedge_demand_20261223/` (provenance `docs/provenance/hedge_demand_20261223.json`).
Review: `docs/reviews/hedge_demand_20261223.md`.

## Sample
- 109 Kraken PF_ perps on HL; 55 kept with a DefiLlama schedule and the frozen price check, 46 without a schedule,
  8 dropped by the check (JTO, ONDO, MNT, EIGEN, KAITO, SYRUP, XPL, MON: ratios 3.2-3.9, the same tokens after the
  fourth-quarter price fall, not ticker collisions; see the sensitivity below).
- 2,142 coin-weeks over 39 weeks (2026-01-01..09-30, rows before 2026-10-01 only), about 55 coins a week; 14,998
  coin-days for the event study; 70 R179 insider cliffs on 11 coins.

## Verdicts (frozen rules)
| Hypothesis | Estimate (bp/day) | Inference | Verdict |
|---|---|---|---|
| H1 cross-section: upcoming insider unlocks (log1p % circ, 90 d) raise the Kraken discount | -2.24 per sd; -2.46 per log1p-% unit | NW t -4.82 (FM t -6.41), 4/39 weeks > 0, CI95 -3.16..-1.33 | **REVERSED** |
| H2 the discount deepens before insider cliffs and recovers after | pre -1.45, post -2.28, post-pre -0.83 | t -0.61 / -0.82 / -0.97; placebo p 0.52 (same coin), 0.84 (same date) | NOT SUPPORTED |
| H3 the calendar explains the Jan-Sep compression of the held coins' Kraken part | predicted +1.15 (CI90 +0.76..+1.54) vs actual -9.28 | wrong sign | DOES NOT EXPLAIN |
| H4 average short size grows before insider cliffs | -0.023 log units | t -0.15 | NOT SUPPORTED |

Registry verdict: **NULL** (34 trials: 17 frozen + 17 in the ratio-4 sensitivity rerun; program trials before
this lane 9,786,592).

## Power
- T1: MDE 1.16 bp/day per sd (80%, one-sided 5%); the estimate is twice that, with the opposite sign.
- T2: MDE 5.86 bp/day for the pre-cliff mean; power 0.21 at 2 bp/day. Effects below about 6 bp/day before cliffs
  are not excluded. Five of the 11 event coins (ENA, GRASS, SEI, STRK, ZRO) unlock monthly, so every one of their
  days lies in a window: for them only post minus pre is identified. The levels rest on JUP, LINK, MELANIA, PUMP,
  PYTH and TRUMP.

## Sensitivity (decides nothing): the 8 price-check drops kept (`--ratio-max 4`, 63 coins, 86 events on 15 coins)
T1 -1.18 per sd (NW t -2.64, 12/39 weeks > 0); T2 pre +1.53 (t 0.47), placebo p 0.22 / 0.24; T2b +1.61 (t 0.92);
H4 +0.16 (t 0.82). Verdicts unchanged.

## Cost
No trading rule is scored here. A filter built on this result would have to report costs at 1x/2x/3x; none is
proposed for money.

## Not checked
Point-in-time calendar (latest-vintage snapshot of 2026-12-23); survivor-only universe (Kraken listings of
2026-12-21); who the large shorts are; hedges placed on other venues or OTC; hourly timing around cliffs. The supply
denominator differs from CoinGecko's circulating supply by more than 25% on 14 of 55 coins (supply_check.csv).
