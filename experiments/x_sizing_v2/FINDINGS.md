# FINDINGS: x_sizing_v2 (R928), R871's account paths, netted tail and exact Kelly on 297 priced days

Registry: one row, **R928** (14 trials, lane family `carry`). PREREG sha256 `9252c9c5`, frozen in b52b02af4 with
F1000-F1002 before any account-path statistic on the 175 newly priced days. Gate 0, seen rows before 2026-10-01 only.

**Verdicts**
- **T1 (decisive): HOLD.** On 297 priced days the exact Kelly step still stops at the 3x cap: f* 3.00, half-Kelly
  **1.50x** (rule: HOLD if f*/2 >= 1.45). R871's own label stays CAP (f*/2 < 2). The owner's guide keeps 1.5x.
  The result depends on the window: tails fitted on June-September alone give f*/2 1.14 (LOWER).
- **T2:** with real prices the accounts move more than R871 said (p99 excursion 3.49% / 4.14% against 2.97% / 3.45%),
  but over 297 days no account came near liquidation at 1-3x (0 near days; at 2x the closest move was 32% of the
  distance). The band rule needs 1.2 transfers a year at 2x (R871: 0) and 4.9 at 3x (R871: 2.5). The model's
  liquidation rates are far lower on 297 days than on the 122 summer days.
- **T3 (label, allocator input):** allocator v4's pooled netted tail (M1315) on 297 priced days: xi 0.22 (59
  exceedances of 592), P(liq) a year at 2x Kraken **0.0006** / Hyperliquid **0.0004**, against v4's current fit on
  R871's 122 priced rows (xi 0.40, 0.023 / 0.017). That is about 40 times lighter.

Run: `scripts/sizing2_fetch.py` (data), `scripts/run_x_sizing_v2.py calib` and `power` (before the freeze, on the
already-priced days), `scripts/run_x_sizing_v2.py run` (verifies the PREREG; 27 s), `scripts/x_sizing_v2_posthoc.py`
(post hoc, labelled). Outputs: `calibration.json`, `power.json`, `results/summary.json`, `results/accounts_daily.csv`
(same columns as R871's, the input for `scripts/allocate.py --tail-fit priced`), `results/posthoc.json`.

## Prices
- **Kraken: 1h mark** on every day. KRAKENHIST's marks (92 contracts) and this lane's 12 Kraken requests price
  2025-12-08..16; INDEXGAP's marks price the rest. THINHIST's trade candles start 2025-12-16 22:00, so they cannot
  price those 9 days. The 12 new files join INDEXGAP with 0.0 bp at all 12 seams.
- **Hyperliquid: trade candles, not marks.** `candleSnapshot` serves no mark candles. It also serves only the latest
  5,000 candles per interval: the 1h probe for 2025-12-07..09 returned `[]`, and on 2026-12-23 the earliest 1h candle
  was 2026-05-29 09:00. Before 2026-06-01 the Hyperliquid account therefore uses 4h trade closes (46 coins) as anchors.
  The hours between them are Kraken's hourly mark times the Hyperliquid/Kraken basis, log-linear between anchors
  (M1322). On 2026-06-02..09-30, where the 1h truth exists, this fill gives a p99 excursion within 0.7% of the 1h one
  (4.45% vs 4.48%, daily correlation of X 0.999). Holding the 4h close flat understates it by 13% (3.90%).
- **No backfill.** A held coin with a missing close among a day's 25 raises `PriceGap`, and no such gap occurred. The
  file has 0 days with no account move while a position is open; R871's had 175.
- **Delisted Hyperliquid legs.** Hyperliquid's candles stop on 2026-05-05 08:00 for MEW and on 2026-05-25 12:00 for
  CHILLGUY, but R508's book still holds both to 2026-05-06 and 2026-05-26. On those hours Kraken's mark times the last
  basis stands in, as R871's rule says. A book that holds a leg after its venue stops trading it looks like the
  dead-leg pattern `lab/xfund_v2.py` already has (the NU case). This lane did not check R508's funding on those days.

## T1: exact Kelly (R871's T3, priced tails)
X = the daily net at 1x leverage and 14 bp a leg. The level is set to R871's posterior 1.69 bp/day, so the only change
from R871 is the priced tails. The sample has sd 18.6 bp/day and mu/sigma^2 48.7. Its left tail is spliced with GPD
draws, and per-side jumps come from the per-account tails. There are 200,000 draws.

| Tails fitted on | f* | f*/2 | Rule | Jump cost bp/day at 2x / 3x | Growth bp/day at 1 / 1.5 / 2 / 3x |
|---|---|---|---|---|---|
| **297 priced days (primary)** | **3.00** | **1.50** | **HOLD** | 0.04 / 0.29 | 1.60 / 2.38 / 3.13 / 4.42 |
| same, in-sample level 6.90 | 3.00 | 1.50 | HOLD | 0.04 / 0.29 | 6.81 / 10.19 / 13.54 / 20.01 |
| same, allocator v4 level 1.33 | 3.00 | 1.50 | HOLD | 0.04 / 0.29 | 1.24 / 1.84 / 2.41 / 3.34 |
| 288 days from 2025-12-17 | 3.00 | 1.50 | HOLD | 0.05 / 0.33 | |
| 122 days 2026-06-01..09-30 (this lane's marks) | 2.27 | 1.14 | LOWER | 1.20 / 3.82 | 1.34 / 1.76 / 1.97 / 0.89 |
| R871's 122 priced rows (Kraken trades) | 2.19 | 1.10 | LOWER | 0.97 / 3.16 | 1.42 / 1.97 / 2.21 / 1.55 |
| R871's 297 rows, 175 zero-filled (reproduction) | 3.00 | 1.50 | HOLD | 0.11 / 0.60 | 1.59 / 2.35 / 3.06 / 4.11 |
| 297 days, step fill (sensitivity) | 2.99 | 1.495 | HOLD | 0.01 / 0.13 | |
| 297 days, allocator v4's pooled tail | 3.00 | 1.50 | HOLD | 0.02 / 0.12 | |

- **Reproduction.** On R871's own committed accounts, f* is 3.00 and the growth is 1.594 / 2.347 at 1 / 1.5x, equal to
  R871's. At 2 / 3x it is 3.060 / 4.109, against R871's 3.067 / 4.128. R871's CSV keeps 8 significant digits, which
  moves its GARCH fits a little; its recomputed liquidation rates are up to 35% above its summary's. This explanation
  was not checked further.
- **Why the window matters.** The power scan before the freeze (`power.json`) showed that the cap stops binding once
  Hyperliquid's model liquidations at 3x pass about 0.15 a year. The 122 summer days give 0.31-0.37 a year (Hyperliquid
  GPD xi 0.63-0.70, from only 12 exceedances), so f*/2 is about 1.1. The 297 days give 0.018 a year (xi 0.26, 30
  exceedances), so the cap binds. December-May was calmer: the Hyperliquid p99 was 3.19% against 4.48% in the summer.
- **Owner's guide.** `docs/guides/MODE_EMPLOI_CARRY.fr.md` lines 54 and 115 keep the 1.5x half-Kelly. One caveat is
  worth adding: on June-September alone, the same step gives about 1.1x.

## T2: account tails and the band rule, side by side
Distances at 2x are 33.5% for Kraken and 37.0% for Hyperliquid (3x: 19.2% / 21.3%). Model liquidations a year use
R871's per-account conditional EVT.

| Window | p99 X Kraken / HL | max X | sd R | Model liq/yr Kraken 1 / 1.5 / 2 / 3x | HL 1 / 1.5 / 2 / 3x | Band transfers/yr 1 / 1.5 / 2 / 3x | Closest at 2x |
|---|---|---|---|---|---|---|---|
| **v2, 297 days** | **3.49% / 4.14%** | 4.45% / 9.79% | 1.22% / 1.22% | ~0 / ~0 / ~0 / 0.00001 | 0.0001 / 0.0006 / **0.0023** / 0.018 | 0 / 0 / **1.2** / 4.9 | 0.32 |
| v2, 175 new days | 3.07% / 3.19% | 3.48% / 6.35% | 1.03% / 1.02% | ~0 | ~0 / ~0 / ~0 / 0.0003 | 0 / 0 / 0 / 2.1 | 0.26 |
| v2, 122 days from 06-01 | 4.14% / 4.48% | 4.45% / 9.79% | 1.45% / 1.45% | ~0 | 0.047 / 0.092 / 0.157 / 0.365 | 0 / 0 / 0 / 6.0 | 0.24 |
| v2, 288 days from 12-17 | 3.50% / 4.18% | 4.45% / 9.79% | 1.22% / 1.22% | ~0 | 0.0002 / 0.001 / 0.0033 / 0.023 | 0 / 0 / 0 / 5.1 | 0.30 |
| R871 as published (297, 175 zeros) | 2.97% / 3.45% | 4.31% / 9.79% | 0.95% / 0.93% | 0.002 / 0.008 / 0.019 / 0.075 | 0.001 / 0.003 / 0.007 / 0.033 | 0 / 0 / 0 / 2.5 | 0.24 |
| R871's 122 priced rows (recomputed) | 3.78% / 4.48% | 4.31% / 9.79% | 1.49% / 1.45% | ~0 | 0.032 / 0.068 / 0.121 / 0.308 | 0 / 0 / 0 / 6.0 | 0.24 |
| allocator v4 now (pooled, R871's 122) | 3.78% / 4.48% | | | 0.003 / 0.009 / 0.023 / 0.097 | 0.002 / 0.007 / 0.017 / 0.070 | | |
| v2 one-direction contrast, 297 | 9.85% / 10.21% | 15.87% / 13.53% | 3.55% / 3.55% | 0 / 0 / 0.0004 / 0.10 | 0 / 0 / 0 / 0.017 | 4.9 / 4.9 / 18.4 / 34.4 | 0.45 |

- **Measured, not modelled.** There were 0 near-liquidation days and 0 liquidations on the real mixed book at 1, 1.5,
  2 and 3x in every window. At 3x the closest move was 0.53 of the distance. The one-direction contrast has 2 near
  days and 1 liquidation at 3x.
- **The model is unstable.** The per-account Hyperliquid xi is 0.26 on 297 days, 0.10 on the 175 new days and 0.70 on
  the 122 summer days. The modelled 2x rate moves with it: 0.0023, ~0 and 0.157 a year (once in 430 years, never, once
  in 6 years). With 12-30 exceedances the shape is not pinned down. The Kraken account's tail is light on real prices
  (xi 0.03 on 297 days, negative in the subsets), and its R871 xi of 0.41 came from the zero days.
- F1001 (Hyperliquid at 2x >= 0.017 a year, p 0.75): **0** (0.0023). F1002 (at least one transfer at 2x, p 0.55):
  **1**. F1000 (HOLD, p 0.30): **1**. The three forecasts have a Brier score of 0.42.

## T3 (label): the netted tail for allocator v4
`scripts/allocate.py` `netted_priced` was imported read-only and run on this lane's `results/accounts_daily.csv`. It
dropped 0 zero-filled days.

| Input | Days | Pooled GPD xi / beta / u (k of n) | p99 X Kraken / HL | P(liq)/yr Kraken 1 / 1.5 / 2 / 3x | HL 1 / 1.5 / 2 / 3x |
|---|---|---|---|---|---|
| **v2, 297 priced days** | 297 | 0.216 / 0.544 / 1.59 (59 of 592) | 3.49% / 4.14% | 0.00002 / 0.00013 / 0.00064 / 0.0072 | 0.00001 / 0.00009 / 0.00042 / 0.0049 |
| R871's 122 priced rows (v4 now) | 122 | 0.404 / 0.437 / 1.61 (24 of 242) | 3.78% / 4.48% | 0.0029 / 0.0095 / 0.023 / 0.097 | 0.0021 / 0.0068 / 0.017 / 0.070 |

The second row reproduces `docs/reviews/allocator_v4_20261223.md` line 134 exactly. The orchestrator can rerun the
allocator on this file. Both fits are in sample and come from short windows (10 months against 4). The 297-day fit
uses 2.4 times the data, and the 122-day fit shows what a summer like 2026's does to it.

## Data checks
- **Price part (R871's check).** The pair's price part rebuilt from the hourly closes has a correlation with R508's
  committed daily price part of only 0.018 (297 days), 0.021 (175) and 0.012 (122). Post hoc (`posthoc.json`), R871's
  trade-close accounts on their 122 priced days correlate 0.99999999 with it. So R508's price part is the trade-close
  basis, and the Kraken mark departs from the trade price by the perpetual's premium. The account moves themselves
  agree: R correlates 0.986 (Kraken mark vs trade) and 0.9998 (Hyperliquid) between R871 and this lane on those days.
  For margin and liquidation the mark is the right price; for realised P&L it is not.
- **Hyperliquid anchors against Kraken's mark** (median |log basis| per coin, 46 coins): the median coin is 13.7 bp and
  the largest real ones are NOT 37.9 and BRETT 35.7. NEIRO, BONK and FLOKI show about 69,000 bp because Hyperliquid
  quotes kNEIRO, kBONK and kFLOKI per 1,000 tokens. Net of the factor they are 21.7 / 1.5 / -5.3 bp. Returns are not
  affected.
- Days with no account move while a position is open: 0.

## Costs, cash and trials
The book is R871's, unchanged: 7.35 / 6.90 / 6.44 bp/day at 1x leverage and 1x / 2x / 3x costs (7 / 14 / 21 bp a leg).
Cash pays 1.13 bp/day and the stake's bar is 1.52. This lane only changes the risk side. Trials: 9 + 4 + 1 = 14. No
hit is claimed; T1 is a sizing description.

## Not checked
- Hyperliquid's own mark: only trade candles exist. The hours inside each 4h block before June are Kraken-shaped.
- Hourly highs and lows are not used (R871's method), so excursions within the hour are missed.
- The 297 days contain no crash day. The crash wick stress of R871 (43.8%) is not rerun.
- R508's book after Hyperliquid stopped trading MEW and CHILLGUY was not audited.
- No row at or after 2026-10-01 was read. No order, key or transfer.
