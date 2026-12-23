# FINDINGS: x_segment_v1 (R883), market segmentation and CARRY_KHL's Kraken-minus-Hyperliquid level gap

- **Registry:** R883, DONE, PARTIAL, 56 trials. PREREG sha256 `91fc4af5...` frozen in ac394eb36 before any outcome
  statistic (power only before it: `power.json`). One read, 2026-12-23 ~05:00 UTC, `scripts/run_x_segment.py run`;
  post hoc reads in `scripts/x_segment_posthoc.py` (`results/posthoc.json`, labeled, never deciding).
- **Data:** seen rows only. Funding `t < 2026-10-01` filtered inside pyarrow; Kraken's hourly funding exists from
  2025-12-17 09:00 UTC (the venue serves one year), so the sample is 287 days, 106 of CARRY_KHL's 111 pairs, 729,157
  coin-hours. Kraken analytics daily 2023-05-31..2026-09-30 (109 coins).
- **Second source:** Hyperliquid's own `fundingHistory` API equals the funding files on 72/72 hours (BTC, SOL, DOGE,
  2026-03-02; `results/second_source_hl.json`). Kraken's funding was **not** checked against a second source: its
  history endpoint has no end-date parameter, so a call would return reserved rows (after 2026-09-30).

## Verdict
- **H2 clock segmentation (deciding): gap PASS0, Kraken level NULL0.** Lane verdict PARTIAL: the gap test passes by the
  frozen rule at the margin, and the shape of the intraday cycle does not single out EU hours.
- **H1 promotions (descriptive):** no promotion window moves the gap or Kraken's level beyond ordinary two-week swings.
- **H3 regulatory dates (descriptive):** nothing beyond the placebo range either.

## H2: the gap in EU hours (covered hours 07:00-16:00 UTC) minus the other 15 hours, daily cross-coin mean
| Series | Mean bp/day | NW SE | t | Holm p | Months > 0 | Verdict |
|---|---|---|---|---|---|---|
| Gap Kraken - HL | **+0.652** | 0.321 | 2.03 | 0.042 | 8 of 10 | PASS0 |
| Kraken level | +0.456 | 0.325 | 1.41 | 0.080 | 5 of 10 | NULL0 |
| HL level (not deciding) | -0.196 | 0.059 | -3.30 | - | 3 of 10 | - |

- Robustness: Kraken stamps shifted +1 h, t 2.34 (+0.74); -1 h, t 1.83 (+0.52).
- **Block placebo:** the EU block ranks **5th of the 24 cyclic 9-hour blocks**. The gap's cycle peaks for blocks
  starting 03:00-06:00 UTC (+0.70..+0.81) and bottoms for blocks starting 17:00-21:00 (-0.62..-0.68). The gap is high
  from the Asian afternoon through the European morning and low in the US afternoon. That is as much a US-hours dip as
  an EU-hours rise.
- **Hour profile** (`results/hour_profile.csv`): Kraken's covered hour 23:00 (settled at 00:00 UTC) is the deepest
  point, Kraken -2.19 and gap -1.85 bp/day; covered hour 07:00 is the highest, gap +1.18.
- Post hoc: dropping covered hours 23 and 0 from the off block cuts the contrast to +0.48 (t 1.53). Part of the
  pass is Kraken's midnight-UTC dip, a venue-mechanics feature rather than an EU population effect.
- Post hoc, by half: 2025-12-17..2026-04-30 **+0.03 (t 0.07)**; 2026-05-01..2026-09-30 **+1.20 (t 2.67)**. June 2026 is the
  largest month (+2.40), the month of Kraken's Europe Switch campaign before MiCA's 2026-07-01 deadline.
- Size: the EU-hours excess is about 4% of the gap's typical size (mean |gap| over coin-days 12-22 bp/day by month).

## H1 and H3: 14-day windows, placebo dates (`results/windows.csv`)
- 42 of 50 cells are computable; 30 have the predicted sign, but **only 1 has a two-sided placebo share below 0.10**:
  Kraken's USD volume fell 0.63 log points after the EU-launch KFEE credit ended (E2, 2025-12-17; placebo
  percentile 0.9, share 0.095; one cell of 42, so about 4 such cells are expected by chance).
- Gap windows in the funding sample (placebo SD 3.77 bp/day, 159 placebo days): E3 Europe Switch start +4.37 (pct 86,
  share 0.31); E4 TradingView KFEE start +2.72 (0.49); G3 MiCA transition end +1.41 (0.74); E5 fee waiver end -1.75
  (0.66); E6 sweepstakes end +3.20 (wrong sign, 0.45); E7 TradingView end -2.25 (0.53). Kraken's level moves the same
  way (E3 +4.85, E4 +4.26, share 0.30-0.36). Four of five promotion windows have the predicted sign (F352 resolves 1),
  but that happens by chance about 19% of the time, and none of the windows is outside the placebo range.
- Accounts with positions (log, placebo SD 0.082): +0.072 after E4, +0.078 after G3, +0.090 after E7 (wrong sign).
  Long share of accounts (placebo SD 1.6 points): every change is 1.3 points or less. The promotions did not visibly
  bring a wave of new long accounts to Kraken's perps.

## What it implies for the edge's persistence and the allocator
- **Segmentation shows up only as a small intraday cycle.** The EU-hours excess (+0.65 bp/day, of which +0.46 is
  Kraken's own level) is about 4% of the level gap, and it appears only from 2026-05. The level gap itself is a slow
  coin-level difference that changes sign. Coin-days with Kraken above HL ran 25-42% by month, and the signed
  cross-coin gap went from +4.96 (Jan) to -5.07 (Jun) to +0.71 (Sep) bp/day (posthoc P3). The data fit two
  segmented populations whose net demand drifts. EU-hours flow is not what sets the level.
- **The decay (post hoc, `results/posthoc.json`).**
  - The mean |daily gap| over coins has no trend (12.9 Dec, 21.8 Jun, 12.1 Sep; slope -0.03 bp/day per month, P3).
    That statistic is dominated by day-to-day noise.
  - The persistent part the book selects does decay (P5). Per coin, |trailing 14-day mean gap| over the top 20 coins
    runs 45.3 (Dec), 49.3 (Mar), 36.7 (Apr), 30.2 (Jul), 20.1 (Sep) bp/day: a log-linear half-life of **8.5 months**.
    Over all coins it falls from 10.5 to 6.4, a half-life of 13.9 months.
  - R508's committed two-direction book (P4, streamed and stopped at the cut) nets at 2x 7.25 (Dec), 14.25 (Jan),
    9.44, 7.43, 5.52, 5.16, 8.26 (Jun), 3.68, 4.60, 3.61 (Sep) bp/day: a half-life of **6.1 months**.
  - The 3.9-month half-life measures the Kraken-long direction only (KRAKENWHY's held proxy 12.2 -> 2.9). CARRY_KHL as
    booked decays more slowly: 6.1 months on its own net, 8.5 on the gap it selects.
  - The allocator's "half-life 3.9 months -> cash" sensitivity row is too fast for this book. A 6-8.5-month half-life
    is the better input.
  - It still declines. At 6.1 months, September's 3.61 bp/day at 2x would reach the stake bar (1.52) in about 7.6
    months (May 2027) and cash (1.13) in about 10 months. That is an extrapolation of an in-sample backtest, not a
    forecast.
  - Segmentation gives no reason to expect a reversal: Kraken's 2026 EU recruitment drive added a small intraday
    component while the persistent gap kept shrinking.
- **Timing input:** none. Promotions are public in advance, but none moved the gap beyond the placebo range. The
  intraday cycle cannot be traded. Holding the pair for the 9 EU hours earns about 0.65 x 9/24 = 0.24 bp of notional
  a day. A daily in-and-out round trip costs 2 x (18 + 7.6) = 51 bp at 1x measured costs (R510), 102 at 2x and 154 at
  3x, about 200 times the gain. The carry's cash bar (1.13 bp/day) and the stake bar (1.52) are unchanged by this
  lane, because no book was traded.

## Not checked
- Kraken's funding against a second source (see above). Kraken's exact settlement convention (whether the rate at s
  covers [s-1h, s)); the +-1 h shifts bracket it.
- The fee-waiver start (06-19) is inferred (terms: "the date communicated by Kraken"). The EU-launch KFEE dates
  (2025-11-18..12-16) come from the campaign brief. Kraken's article now returns 404.
- Who trades in EU hours: Kraken publishes no account geography. The segmentation reading is indirect.
