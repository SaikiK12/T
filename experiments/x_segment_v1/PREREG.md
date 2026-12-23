# PREREG: x_segment_v1, is CARRY_KHL's Kraken-minus-Hyperliquid funding level set by a segmented EU population?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R883
- **Owner (single writer):** Kiro unit SEGMENT, branch `kiro/w7-segment`
- **Date registered (UTC):** 2026-12-23

Method rows: M1185 (H2 clock segmentation), M1186 (H1 promotion windows), M1187 (H3 regulatory dates). Gate-0 screen
on seen data only (rows before 2026-10-01). No reserved sample is read, pass or fail.

## Question
SIZING (`docs/reviews/sizing_20261223.md`) found that CARRY_KHL earns a two-direction level gap between Kraken's and
Hyperliquid's funding (level part +7.51 bp/day; HL design part +0.14). Hypothesis (Gromb and Vayanos 2002 on
segmented arbitrage; Shleifer and Vishny 1997 limits to arbitrage): Kraken's EEA perps draw EU retail and regulated
traders that Hyperliquid does not, capital moves between the two at a cost (KYC, transfers, leverage caps), and
Kraken's level follows that population's net demand. Retail's usual side is long, so more EU retail flow on Kraken
means a higher Kraken funding rate relative to HL's.
- **H2 (deciding), clock segmentation:** the Kraken-minus-HL gap is higher in EU hours (covered hours 07:00-16:00 UTC)
  than in the other 15 hours of the same day. Predicted sign positive. Same test on Kraken's own level.
- **H1 (descriptive), promotions:** at the start of a Kraken promotion that recruits EU accounts the gap and Kraken's
  level rise; at its end they fall; Kraken's account counts and USD volume move the same way.
- **H3 (descriptive), regulatory dates:** the same window changes around MiCA's full application (2024-12-30), Kraken's
  MiFID II EEA derivatives launch (2025-05-20) and the end of MiCA's transition (2026-07-01, France included).

## Power (run before this file was written: `scripts/run_x_segment.py power`, `experiments/x_segment_v1/power.json`)
- Hourly sample: 106 of the 111 CARRY_KHL pairs have both venues' hourly files (5 HL files missing: PIXEL, PEOPLE,
  ACE, PNUT, USUAL); Kraken's hourly funding exists 2025-12-17 09:00 .. 2026-09-30 23:00 UTC only (the venue API
  serves one year; `docs/provenance/allvenue_funding.json`). 729,157 coin-hours, 30,326 coin-days, 287 days, median
  106 coins a day.
- The daily cross-coin EU-hours contrast of the gap has SD 5.25 bp/day and AR(1) 0.107; Newey-West (lag 7) SE
  0.321 bp/day, so **MDE80 (two-sided 5%) = 0.90 bp/day**. Its mean was not computed before this freeze.
- Promotion events with full 14-day funding windows on both sides: 5 (E3-E7), all inside 2026-06-19..2026-09-01 and
  overlapping (one campaign around MiCA's 2026-07-01 deadline). **Fewer than 6, so H1 is descriptive** (brief).
  Kraken analytics (daily, 2023-05-31..2026-09-30) cover all 10 dates.

## Universe
- `experiments/xfund_eea_v1/symbols.csv` (R508's frozen table, 111 Kraken `PF_` / Hyperliquid pairs = CARRY_KHL's
  universe; current survivors: Kraken perps delisted before 2026-11 are missing, reported not corrected).
- Kraken analytics: the 109 `PF_` symbols of `data/kraken_analytics_20261222/universe.csv` (KRAKENWHY).

## Data (all filtered at read time)
- Funding: `data/allvenue_funding/kraken/funding/<PF_>.parquet` and `.../hyperliquid/funding/<coin>.parquet`, columns
  t, rate_per_hour, interval_h; pyarrow filter `t < 1790812800000` (2026-10-01 00:00 UTC); hourly settlements only
  (interval_h = 1; both venues settle hourly over the whole Kraken window). Units: rate_per_hour is a fraction of
  notional per hour, positive = paid by longs (`lab/kraken.py:5-6`).
- Kraken analytics daily JSON (`long-short-info`: longCount, shortCount; `trade-volume`: base units), buckets with
  timestamp + interval > cut skipped while parsing (none on disk); USD volume = base volume x Kraken daily close
  (`data/allvenue_funding/kraken/bars`, pyarrow filter `t < cut`).
- Event dates: `docs/reviews/segment_20261223/sources.json` (URL, fetch UTC, HTTP status, sha256 of the raw HTML,
  quotes).

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, units | Window and close rule | Available? | Vintage |
|---|---|---|---|---|---|
| g = (k - h) x 24 x 1e4 | Kraken and HL rate_per_hour | venues' published hourly rates, bp/day | the covered hour [s-1h, s), s = settlement time rounded to the hour | published at s | as published, no revision |
| EU block | hour of day of the covered hour | UTC | h = 7..15 (07:00-16:00) vs the other 15 hours, same UTC day | fixed | fixed |
| coin-day contrast D_i,d | g | bp/day | mean over EU hours minus mean over other hours; needs >= 6 of 9 and >= 10 of 15 hours | after the day | - |
| daily contrast D_d | D_i,d | bp/day | equal-weight mean over coins with a contrast that day, >= 20 coins | after the day | survivors |
| daily gap G_d, Kraken level K_d | g, k | bp/day | coin-day mean over >= 20 hours, then equal-weight cross-coin mean (>= 20 coins) | after the day | survivors |
| accounts, long share, USD volume | longCount, shortCount, trade volume, close | Kraken analytics | daily bucket; log(long+short), long/(long+short), log(volume x close); cross-coin mean (>= 20 coins) | after the day | survivors |
| event day e | public terms pages | UTC date | first day of the new regime: a start date, or the day after an end date | public in advance | page as fetched 2026-12-23 |

## Rule and search space
### H2 (deciding)
- Statistic: mean over days of D_d; t from Newey-West (Bartlett, lag 7) on the daily series. Each calendar day is one
  cluster (the cross-coin mean collapses coins within a day); NW handles serial correlation across days.
- Two deciding tests: (a) the gap g, (b) Kraken's own level k. One-sided p for a positive mean (normal), Holm over the
  two.
- Verdict per test: **PASS0** if Holm p < 0.05 and mean > 0; **REVERSED** if t < -2; else **NULL0**. The lane's
  segmentation verdict follows (a), the gap, since H2 asks for an effect beyond HL's own hourly pattern.
- Non-deciding robustness: Kraken's stamps shifted +1 h and -1 h against HL's (Kraken's settlement convention may
  differ from HL's by an hour); HL's own contrast; months with a positive mean; the hour-of-day profile; the gap
  contrast for all 24 cyclic 9-hour blocks with the EU block's rank (block placebo).

### H1 and H3 (descriptive)
- Events (id, event day e, kind, predicted sign of the change):

| id | e | kind | sign | source (sources.json) |
|---|---|---|---|---|
| E1 | 2025-11-18 | promo start | + | EU launch KFEE credit promotion 2025-11-18..2025-12-16 (dates from the campaign brief; Kraken's article `support.kraken.com/articles/eu-launch-giveaway` now returns 404, its title found by web search) |
| E2 | 2025-12-17 | promo end | - | same, ended 2025-12-16 |
| E3 | 2026-06-19 | promo start | + | Europe Switch: EEA deposit sweepstakes from June 19 (cointribune 2026-06-29) and the EEA new-account futures fee waiver (terms: start "communicated by Kraken"; 30 days per cointribune, ending 2026-07-19, so its start is inferred as 06-19) |
| E4 | 2026-06-29 | promo start | + | TradingView launch KFEE credit 2026-06-29 00:00..08-31 23:59 UTC (EEA, US, Canada and others: not EU-only) |
| E5 | 2026-07-20 | promo end | - | EEA futures fee waiver ends 2026-07-19 (terms page) |
| E6 | 2026-08-01 | promo end | - | Europe Switch draw closes 2026-07-31 |
| E7 | 2026-09-01 | promo end | - | TradingView KFEE credit ends 2026-08-31 |
| G1 | 2024-12-30 | regulatory | + | MiCA full application |
| G2 | 2025-05-20 | regulatory | + | Kraken MiFID II derivatives for EEA clients (Business Wire 2025-05-20; page 403, search snippet only) |
| G3 | 2026-07-01 | regulatory | + | MiCA transition ends EEA-wide (europe-switch page) |

  Not used: Kraken's New Customer Bitcoin Reward (2026-11-01..2027-04-30) lies after the cut; the EEA Unified Wallet
  and EUR-margined perps have no exact launch date in the fetched sources.
- Window change for a daily series s at event day e: mean(s over [e, e+13]) - mean(s over [e-14, e-1]); NaN if a side
  has fewer than 7 days.
- Outcomes: G_d (gap), K_d (Kraken level), log accounts, long share, log USD volume: 5 x 10 = 50 cells (funding cells
  for E1, E2, G1, G2 are NaN: no Kraken funding then).
- Placebo dates: every day of the same series with full windows that lies more than 14 days from every one of the 10
  event days. Report the event's percentile among the placebo changes and the two-sided share of placebo changes at
  least as large in magnitude. Placebo days are the randomization distribution (one value per calendar day, so the
  within-day correlation of coins is kept). No verdict; "consistent with H1" means the predicted sign with a two-sided
  placebo share below 0.10.

## Splits and cost
- Seen data only (< 2026-10-01). No PnL is computed: the outcomes are funding levels, not a strategy. The 1x/2x/3x
  cost read belongs to the implication for CARRY_KHL (FINDINGS states it with SIZING's and R510's measured costs).

## Gates
- H2 gap PASS0 (above) = gate-0 evidence for clock segmentation on seen data. It buys no money and no forward lane by
  itself; a timing rule from it would be a new lane with its own id and costs.

## Null
- H2: zero mean of the daily contrast (NW t, normal). H1/H3: the placebo-date distribution. No seed (no resampling).

## Multiplicity
- Trials in this lane: 56 = H2 deciding 2 + Kraken shifts 2 + HL own 1 + block placebo 1 + windows 50. Program trials
  before this lane: 9,786,763 (`registry.program_trials()`); the raw sum is bookkeeping, not an independent-test
  count. The deciding family is H2's two tests (Holm).

## Forecast (outside view, written before the freeze)
- Family base rate (`scripts/base_rates.py --family carry --power 0.9`): 0.46 decided pass share (37 decided), which
  overstates this prior: those are carry books, not mechanism tests.
- Prior that the EU-hours gap is real (pi) 0.3: the premium reflects order-flow imbalance, and Kraken's EEA clients
  trade in EU hours, but cross-venue market makers rebalance within the hour and both venues are dominated by the same
  global flow. Power at 1 bp/day about 0.85 (MDE80 0.90).
- P(PASS0, gap) = 0.3 x 0.85 + 0.7 x 0.025 = 0.27 -> F350 p 0.27. Kraken's own level shares HL's global intraday
  pattern too: F351 p 0.35. H1: at least 4 of the 5 funding-sample promotion windows (E3-E7) with the predicted sign on
  the gap: chance 6/32 = 0.19 if independent; F352 p 0.25.

## Implementation
- `scripts/run_x_segment.py run` verifies this file's sha256 first, refuses a second read (`results/.read_started`),
  and writes `results/summary.json`, `windows.csv`, `daily_series.csv`, `hour_profile.csv`. KATs:
  `tests/test_x_segment.py` (synthetic data only).
