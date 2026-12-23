# FINDINGS: ps_poststress_v1 (R861), limits to arbitrage after dated stress days

**Verdict: NULL0 at gate 0 (exploratory, seen data), registry NULL.** After 18 stress days (equal-weight BTC/ETH
24-hour fall >= 10%, 2021-01-11..2026-01-31), cross-venue funding gaps spike only around the crash and are back, or
lower, within about one day. R275's carry book opened for 30 days after a stress day earns 4.02 bp/day at 2x measured
cost, the same as the always-on book on normal days (+0.13, event-cluster bootstrap p 0.53), and that 4.02 rests on a
single blowout exit.

- **Registry:** R861 (6 trials), method M1181. Program trials 9,786,585 (`registry.program_trials()`).
- **Reproduce:** PREREG sha256 `e03dbfe5...`, frozen in `c8a01161b` before any outcome. `python
  scripts/post_stress.py run` (verifies the PREREG; about 5 minutes on one thread), then `python
  scripts/post_stress.py power`. Outputs in `data/post_stress_20261222/` (pool, `docs/provenance/post_stress_20261222.json`).
- **Full write-up:** `docs/reviews/post_stress_20261222.md`.

## Numbers (bp/day per unit of two-leg capital; costs 7 / 14 / 21 bp per leg-side x measured post-stress ratio 1.016)
| Item | 1x | 2x | 3x |
|---|---|---|---|
| Always-on four-venue book, normal days | 4.28 | 3.89 | 3.50 |
| Always-on, days 1-30 after events, premium over normal | +1.53 | +1.48 (CI90 -3.30..+7.90) | +1.42 |
| Same with blowout exits set apart | -2.03 | -2.09 (CI90 -3.92..-0.08) | -2.14 |
| Gate + Hyperliquid always-on premium (7 events) | -2.23 | -2.40 (CI90 -3.45..-1.08) | -2.57 |
| **V_open(30) ON-day mean (primary)** | 4.74 | **4.02** | 3.30 |
| V_open(30) excess over always-on normal days | +0.46 | **+0.13 (p 0.525)** | -0.20 |
| V_open(30), blowout set apart | 2.23 | 1.51 (excess -2.60, p 0.992) | 0.79 |
| V_open(14) / V_open(60) ON-day mean | 1.35 / 4.31 | 0.27 / 3.79 | -0.81 / 3.28 |

PREREG conditions for the primary at 2x: ON-day mean >= 1.52 (yes), excess p <= 0.0167 (no), leave-one-event-out
minimum > 0 (1.58, yes). The blowout is ALPACA long Binance / short Gate, 2025-04-25..05-01 (+7.22 units, Binance's
delisting squeeze).

## Event study (excess over each event's own pre-window, 90% event-cluster intervals)
- Mean |funding gap| across 13 perp venues: +1.84 bp/day at k = -1 (0.05..4.48), -1.26 over k 1..5 (-3.87..1.14),
  half-life 0.98 days (0.39..24.9). Share of pairs above 2x cost: +9.1 pp at k = 0 (0.8..16.8), then below zero.
- OKX |perp - spot basis|: +3.99 bp at k = 1 (2.10..6.33), half-life 1.16 days. Binance |basis|: no widening;
  Binance signed basis -5.66 bp at k = 0.
- Lighter LLP: +123 bp at k = -1 (3..312), -82 at k = 1 (-224..-1), 5 events. HLP 14-day steps: 8.06 bp/day
  after stress against 10.58 otherwise.

## Tail
After-shocks: another stress day within 14 / 30 / 60 days after 44% / 56% / 72% of events. 170 / 315 / 527 of 720
V_open(30) trades breach an isolated leg at 2x / 3x / 5x leverage (1% maintenance; daily last-trade highs and lows,
an upper bound).

## Deviation from the PREREG
The Abdi-Ranaldo cost multiplier was undefined (normal-day medians 0, infinite on 1,256 of 2,099 days). It was
replaced post hoc by the Tardis effective-spread ratio of five Binance majors on first-of-month days (1.016). Costs
only lower the net, so the base-cost columns bound the verdict.

## Cost sensitivity
1x / 2x / 3x are in the table. No variant clears 2x against the always-on book's normal days.
