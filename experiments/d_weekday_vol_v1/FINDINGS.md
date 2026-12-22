# FINDINGS: d_weekday_vol_v1 (R755). The weekend one-day Deribit straddle at the measured cost

**Verdict: T1 PARTIAL, T2 PARTIAL by the frozen rule; no PASS.** At R751's measured cost (BTC 7.7 bp, ETH 10.0 bp a
straddle on these days), selling the Saturday straddle (T1) earns +16.4 bp gross a day (t 1.46) and **−1.2 bp at 2x,
−9.9 at 3x**. Buying the Sunday straddle (T2) earns +32.0 bp gross (t 1.50), **+14.3 at 2x (t 0.67), +5.5 at 3x**.
Both edges sit in 2025 and reverse in 2026. O3b's "Saturday rich" pattern no longer pays a taker at 2x. T2's positive
mean rests on one day (Sunday 2025-04-06, the tariff crash weekend) and on ETH.

- **Registry row:** R755 (trials: 2; program trials 9,785,971 before, 9,785,973 after, from
  `lab.registry.program_trials('registry/rounds.csv')`)
- **Reproduce:** prereg sha 53aec5877a181ec1ae72f26a2c8098ccca2cfed8f86f0cf20aff02108c3ba99b, frozen and pushed in
  commit 03b5959d9 before the run; `python scripts/run_d_weekday_vol.py run` (one run 2026-12-22, about 20 s,
  `results/.read_started`). Data checked file by file against `docs/provenance/deribit_windows.json`,
  `klines_1h_xasset.json` and `deribit_delivery.json` before and after the run.
- **Outputs:** `results/summary.json`, `results/days.csv` (Saturday and Sunday coin-days: IV, premium, move, native
  move, settlement gap, cost parts), `results/run.log`.

## Verdict table (2024-11-21..2026-11-29; 106 Saturdays, 106 Sundays; one value per calendar day)

| Condition (frozen) | T1 short Saturday | T2 long Sunday |
|---|---|---|
| Mean net at 2x > 0 | −1.2 bp: no | +14.3: yes |
| Mean net at 3x > 0 | −9.9: no | +5.5: yes |
| Plain t at 2x ≥ 2.0 | −0.10: no | 0.67: no |
| Bootstrap t at 2x ≥ 2.0 | −0.10 (p 0.52): no | 0.66 (p 0.26): no |
| 1x net without the largest day > 0 | +5.6: yes | +11.1: yes |
| 2x net > 0 in each half (H1 / H2) | +21.5 / −23.8: no | +58.4 / −29.7: no |
| (a) 2x net at the weekday's own spread > 0 | +0.2: yes | +15.2: yes |
| (b) 2x net against Deribit's settlement > 0 | +1.6: yes | +16.0: yes |
| PASS? | no | no |
| Gross t | 1.46 | 1.50 |
| **Verdict** | **PARTIAL** | **PARTIAL** |

**What the verdicts buy (frozen).** T1: its 2x net is negative, so the Saturday short closes for taker execution.
T2: PARTIAL with a positive mean at 2x and 3x, which the PREREG says makes an exploratory forward lane worth a slot.
My reading of that slot is in "Next" below; the evidence for T2 is weak.

## Gross, costs and net (bp of spot a day; mean of BTC and ETH)

| Trial | Gross (t) | Cost 1x | Net 1x (t) | Net 2x (t) | Net 3x (t) | bp/day 1x / 2x / 3x |
|---|---|---|---|---|---|---|
| T1 short Saturday | +16.4 (1.46) | 8.8 | +7.6 (0.68) | −1.2 (−0.10) | −9.9 (−0.88) | +1.10 / −0.17 / −1.43 |
| T2 long Sunday | +32.0 (1.50) | 8.8 | +23.1 (1.09) | +14.3 (0.67) | +5.5 (0.26) | +3.32 / +2.06 / +0.79 |

The bp/day column is the day's net summed over the window and divided by its 739 calendar days: an overlay on a stake
that holds cash (1.13 bp/day, 3-month bill) on every other day. The stake's bar is 1.52 bp/day
(`docs/reviews/yields_20261203.md`). In sample T2 would lift cash plus overlay to 3.19 bp/day at 2x and 1.92 at 3x,
both above the bar. Its t at 2x is 0.67, so this is not evidence of a payer.

### By year (net 2x, bp a day)

| Trial | 2024 (6 days) | 2025 (52) | 2026 (48) | D ≥ 2026-11-01, after O3b's window |
|---|---|---|---|---|
| T1 | +14.2 | +26.8 (gross +43.7) | −33.3 (gross −15.3) | −65.4 (4 days) |
| T2 | −88.2 | +73.6 (gross +90.5) | −37.0 (gross −18.9) | −58.2 (5 days) |

The pattern matches O3b's year rows: both weekend edges were alive in 2025 and are gone in 2026.

### By coin (net 2x)
- T1: BTC −0.7 (gross +14.7, t 1.67), ETH −3.4 (gross +16.5, t 1.06).
- T2: BTC −1.6 (gross +13.8, t 0.89), **ETH +28.6** (gross +48.6, t 1.65). T2's mean comes from ETH.

### Tails (net 1x)
- T1: 73% of Saturdays win. Best +223 bp (2025-10-11, the day after the 2025-10-10 liquidation cascade). Worst
  −629 bp (2026-01-31). Skew −2.9: the short loses its year on one weekend.
- T2: 43% of Sundays win. Best **+1,292 bp on 2025-04-06**, the Sunday evening before the 2025-04-07 tariff selloff;
  without it the 1x mean is +11.1, the 2x mean +2.3 and the 3x mean −6.55. Worst −234 (2026-02-08). Skew +2.5.
  (T1 without its best day: 2x −3.2, 3x −12.0.)

**Hand check from the raw files** (BTC, Sunday 2025-04-06): 66 trades of BTC-7APR25 within ±2% of the index in
08:00-10:00, 94.8 BTC, amount-weighted IV 51.63%, premium 206.45 bp; Binance close at 10:00 83,039.0 and at 08:00
the next day 75,084.1, move 1,007.0 bp; Deribit's delivery price 75,054.79 (gap 3.9 bp). These match
`results/days.csv`.

### Repriced weekday table (descriptive, not decided on; R751's cost)

| Weekday of entry | Short: gross (t) | Short net 1x / 2x / 3x | Long net 1x / 2x / 3x |
|---|---|---|---|
| Mon | +5.3 (0.31) | −3.5 / −12.3 / −21.1 | −14.1 / −22.9 / −31.8 |
| Tue | +19.0 (1.20) | +10.2 / +1.4 / −7.4 | −27.8 / −36.6 / −45.4 |
| Wed | −10.4 (−0.61) | −19.2 / −28.0 / −36.8 | +1.6 / −7.2 / −16.0 |
| Thu | −32.0 (−1.46) | −42.3 / −52.6 / −62.8 | +21.7 / +11.4 / +1.2 |
| Fri | +20.7 (1.26) | +11.8 / +3.0 / −5.8 | −29.5 / −38.3 / −47.1 |
| Sat (T1) | +16.4 (1.46) | +7.6 / −1.2 / −9.9 | −25.2 / −34.0 / −42.8 |
| Sun (T2) | −32.0 (−1.50) | −40.8 / −49.6 / −58.4 | +23.1 / +14.3 / +5.5 |

No cell has a gross |t| above 1.51. Of the 14 cells, only Sunday-long and Thursday-long keep a positive net at 3x,
and both are post hoc: Thursday was not a trial. Any of them needs a new lane on new data.

## Cost and data checks
- **Cost on the trial days** (R751's coin-year measure): BTC 7.67 bp, ETH 9.96 bp a straddle. The same measure
  restricted to Saturdays or Sundays (leg a) gives BTC 7.18 and 7.71, ETH 9.08 and 9.07: **weekend trades are not
  dearer than weekday trades.** Both are trade-based, so both are lower bounds for a taker who must trade at 10:00.
- **Settlement.** Deribit's published delivery price (the 30-minute index average before 08:00) against the Binance
  08:00 close that O3b and R751 use: median |gap| 8.1 bp (BTC), 9.6 bp (ETH); 95th percentile 27 and 35 bp; mean
  −1.4 and −2.0 bp; largest 70 and 106 bp. R751 called this "a few bp"; it is about 8-10 bp a day, mostly
  symmetric noise. Measured against the real settlement (leg b), both trials keep their sign at 2x: T1 +1.6, T2 +16.0.
  The averaging trims the realized move a little, which helps the short side.

## What could invalidate this, and what it does not show
- **Seen window, gate 0.** O3b and O7 aggregated this window by weekday and year before. The year split above repeats
  what their rows showed (2025 alive, 2026 reversed). Only four Saturdays and five Sundays are after their window.
- **Trade-based cost.** Every cost here comes from trades takers chose to make. A rule that must trade at 10:00 pays
  the quoted spread, which is probably wider. That is why the frozen decision was at 2x and 3x.
- **The entry-hour IV proxy.** The premium is the amount-weighted trade IV of 08:00-10:00, not a 10:00 quote.
- **Power.** T1 had about 54% power at O3b's full-sample 44 bp and under 2% at the 16 bp its year rows implied for
  this window; it saw 16.4 bp. T2 was a futility screen (80% power needs 78 bp gross). A PARTIAL on T2 does not show
  that Sunday is cheap; a NULL would not have shown that it is fair.
- **Not tested:** delta hedging, maker entry, exits before expiry (no marks after 11:00 on disk), SOL and USDC linear
  dailies.

## Program and gate
Gate 0. Two trials, read against program trials 9,785,973. Forecasts: F340 (T1 PASS, 0.03) and F341 (T2 PASS, 0.08)
resolve 0; F342 (T1 2x net > 0, 0.40) resolves 0; F343 (T2 2x net > 0, 0.65) resolves 1.

## Next
- **T1 closes.** The Saturday short straddle at taker cost is at most break-even at 2x, and negative in 2026.
- **T2: the frozen rule grants an exploratory forward slot, and I do not recommend spending it on a trading lane
  yet.** Reasons, all after the run: the 3x mean turns negative without 2025-04-06 (−6.55); the second half is −29.7 bp at
  2x; BTC alone is negative at 2x; and one forward year (52 Sundays, se about 30 bp) cannot confirm a 14 bp net
  (80% power needs about 85 bp). The binding unknown is the real cost at 10:00 on Sunday, not the premium.
- **The useful next step is the summary's rank 3:** a bounded recorder of the Deribit BTC/ETH one-day ATM bid/ask at
  10:00 UTC (public `get_book_summary_by_currency` or `get_order_book`, one snapshot a day). Eight Sundays of quotes
  would show whether the real round trip is under 2x of the trade-based 8.8 bp. If it is not, T2 is dead at any
  plausible premium; if it is, a forward T2 lane can be registered with the quoted cost frozen in.
