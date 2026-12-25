# FINDINGS: x_carrylife_v1 (R943). The carry's lifetime: CARRY_KHL is a closed, ageing population whose gaps shrink with calendar time, not with age

**Gate 0 (2025-12-31..2026-09-29, rows < 2026-10-01): H1 PASS, H2 NULL, H3 NULL. Lane RUNNING / PENDING; T-FWD
(read on or after 2027-06-30T01:00Z) is a monitor by the PREREG's own power rule.**

- **Reproduce.** PREREG 664d6214 frozen in 78101c82b (pushed) before any statistic of D by age, hazard or
  projection. `scripts/run_x_carrylife.py gate0` ran once (marker `results/.read_started`, 2026-12-25T02:07:37Z, no
  crash, no resume, 35 s). Outputs: `results/gate0.json`, `results/coin_weeks.csv.gz` (4,231 coin-weeks in the
  universe, 40 weeks), log `/projects/sandbox/campaign/logs/CARRYLIFE_gate0.log`.
- **The book** (R275 L14d th5% K20 on R508's 111-coin table; R926's per-trade replay, parity-checked against R877's
  `run_book` day by day; per-coin nets add up to the book, asserted): 273 days, 180 trades, 20 slots held every day,
  54 coins ever held, S* = 23.3 coins held per week. Net **6.21 / 5.75 / 5.29 bp/day of book capital at 1x / 2x / 3x**,
  equal to R926's committed r275 cells (`experiments/x_position_v1/results/summary.json`, T2_books/r275/net/whole).
- **Trials 32; program trials 9,789,756.** Holm over H1-H3: adjusted p 5.3e-6 / 1.0 / 1.0.

## Births and deaths (`gate0.json` births, T2)
- **Kraken's listing pace for this book is about zero.** Kraken listed 34 new perps in the window (2025-12-22..
  2026-09-25); 32 are tokenized stocks, commodities, indices or coins Hyperliquid does not list. By R508's symbol rule
  **1** is eligible (MON, 2025-12-22): **0.106 eligible listings per month**. MON is the window's only birth event;
  the other 53 coins ever held are left-censored (present on 2025-12-17).
- **Deaths:** 64 gap deaths on 852 at-risk held coin-weeks (post hoc by month of the last held week: 8, 8, 9, 6, 9, 8,
  9, 7 from January to August), 42 revivals (a gap reopening after >= 4 unheld weeks), **0 venue exits** (no Kraken
  or Hyperliquid symbol of the table stops before the window's last week; the panel looks survivor-built, see Limits).
- The death rate did not rise while the income fell: the book lost money per held coin, not coins.

## T1, the age profile (decisive H1: PASS)
| Age (months) | Coins | Coin-weeks | Mean \|D\| bp/day | Signed D | Held share q | Net when held g (2x) | Per-coin net pi 1x / 2x / 3x | Share of income (2x) |
|---|---|---|---|---|---|---|---|---|
| 0-3 | 1 | 12 | 33.1 | +19.0 | 0.33 | 0.42 | 0.153 / 0.140 / 0.128 | 0.7% |
| 3-6 | 5 | 48 | 20.8 | +7.5 | 0.17 | 0.05 | 0.010 / 0.007 / 0.003 | 0.1% |
| 6-12 | 14 | 167 | 22.2 | +9.5 | 0.21 | 0.62 | 0.133 / 0.129 / 0.125 | 9.5% |
| 12-24 | 49 | 1,244 | 20.1 | +7.6 | 0.34 | 0.34 | 0.121 / 0.113 / 0.106 | 62.5% |
| 24+ | 80 | 2,552 | 5.7 | +3.3 | 0.16 | 0.15 | 0.026 / 0.024 / 0.022 | 27.1% |

(g and pi in bp/day of book capital per coin-week; the book's income is their sum over coins.)
- **H1:** the slope of |D| (winsorized at 119.6 bp/day) on log(1 + age weeks) with week fixed effects is
  **-10.6 bp/day per log-week (SE 2.29, t -4.64; 4,023 coin-weeks, 38 weeks, 106 coins, two-way clusters)**,
  one-sided p 1.8e-6, Holm 5.3e-6: PASS. Signed D (label): -3.76 (t -3.67). The step sits between 12-24 months (20.1)
  and 24+ (5.7): the oldest listings are the liquid majors.
- **Where the money is:** 62.5% of the window's income came from coins aged 12-24 months, 27.1% from 24+, 9.5% from
  6-12; coins under 6 months (6 of them) brought 0.8%.
- **Older history (L155, labels):**
  - KRAKENHIST's 2024-01-01..2025-12-16 rebuild on liquid coin-days (V* $250k; 4,686 coin-weeks, 89 coins): slope
    **-0.63 bp/day per log-week (t -5.62)**; |D| 5.33 (0-3 m), 4.38, 3.98, 3.53, 2.76 (24+). Same sign two years
    earlier, on liquid coins, at a tenth of the thin coins' scale.
  - Bitstamp against HL (14 coins, venue's first full day 2025-02-23): |gap| 91.8 bp/day in the venue's first 4
    weeks, 4.2 in weeks 4-7, 24-27 in weeks 8-15, then 2.4-7.3 to week 83. By the coin's age on the venue: 29.5 in
    its first 4 weeks, 2-5 after 44 weeks.
  - One Trading against HL (10 coins, from 2025-03-28): 3.4-19.4 bp/day over the first 16 weeks, 9-12 in weeks 44-68,
    6.7 and 5.0 at weeks 72-79: no clean venue-age decay.

## T2, the hazard (decisive H2: NULL)
- Fit 392 at-risk weeks (31 deaths, to 2026-04-27), score 306 (24 deaths, 2026-06-01..08-24).
- Baseline (the coin's trailing signed D): out-of-time **AUC 0.690**, Brier 0.0707. Full model (+ 7 causes, ridge 1):
  AUC 0.620, Brier 0.0693. **AUC difference -0.070 (95% -0.172..+0.001), Brier difference -0.0013**; one-sided p
  0.97. The causes together do not beat the coin's own gap.
- **Which cause leads (single-cause labels, AUC difference against the baseline, 500 week-block draws):**
  | Cause | AUC diff | 95% |
  |---|---|---|
  | log Kraken open interest | **+0.027** | +0.008..+0.042 |
  | R926's long/short z | +0.012 | -0.041..+0.054 |
  | other exchanges listing the coin | +0.010 | -0.006..+0.024 |
  | log age | -0.012 | -0.035..+0.003 |
  | Kraken volume | -0.031 | -0.047..-0.013 |
  | HL volume | -0.031 | -0.063..-0.000 |
  | OI 4-week change | -0.038 | -0.094..+0.018 |
  - Only Kraken's open interest adds out-of-time information: the fitted sign (standardized coefficient -0.37) says a
    coin with less open interest on Kraken loses its gap sooner. That is the payer leaving (card item 3c).
  - Arbitrage capital as proxied by other exchanges listing the coin shows nothing (+0.010, CI across 0).
  - With 31 fitted deaths, seven covariates overfit even under the ridge (power.json: MDE80 of the AUC difference
    0.14-0.17 at 20-30 scoring deaths).

## T3, the projection (decisive H3: NULL)
- Fit 2026-01-05..05-25 (21 weeks, S* 22.95), origin 2026-06-01, 106 coins, births 0.183 per month.
- 2x, June / July / August / September 2026:
  | | Jun | Jul | Aug | Sep |
  |---|---|---|---|---|
  | AB projection | 6.62 | 6.18 | 6.05 | 5.93 |
  | realised | 6.07 | 4.10 | 4.81 | 2.01 |
  | persistence | 5.35 | 5.35 | 5.35 | 5.35 |
  | AB-D (label, contaminated) | 5.17 | 4.27 | 3.69 | 3.19 |
- MAE(AB) - MAE(persistence) = **+0.48 bp/day (p 0.85)**: the age-birth model is worse than persistence. AB-D,
  whose half-life was estimated on these months, beats persistence by 0.62 (p 0.20), a contaminated label.
- At 1x the realised months are 6.47 / 4.61 / 5.26 / 2.71, at 3x 5.67 / 3.58 / 4.35 / 1.31.
- September includes the window's closing legs (20 pairs, 40 leg-sides at 14 bp on 09-29, the book's convention):
  that is 0.48 bp/day of the month's mean; without it September is about 2.5 at 2x (arithmetic, not a frozen cell).
- **Reading:** ageing predicts a 10% fall over four months; the book fell 67% from June to September. The decay is
  not the coins getting older, and no births replace them. Post hoc (coin_weeks.csv.gz, January-May against
  June-September, not a frozen cell):
  | Age | \|D\| | Signed D (what the rule earns) | Net when held, 2x |
  |---|---|---|---|
  | 6-12 m | 30.5 -> 10.2 | 13.4 -> 4.0 | 0.97 -> 0.15 |
  | 12-24 m | 20.5 -> 19.2 | 9.0 -> 5.1 | 0.39 -> 0.24 |
  | 24+ m | 4.6 -> 6.9 | 3.0 -> 3.7 | 0.12 -> 0.17 |
  - The income engine (12-24-month coins) kept the size of its gap but lost 44% of its persistent part: the gap
    switches side more often. That matches R923 (after Kraken's 2026-06-02 formula change the rate follows the
    premium 2.67 times more, daily |D| rose, the persistent gap fell). The 6-12-month coins' gaps collapsed. The
    oldest coins did slightly better.

## "Until when" (origin 2026-10-01; profile on 2026-06-29..09-21, S* 23.9, 106 coins, eligible pace 0.106/month)
| Model, 2x | Oct 2026 | +12 months | +24 months | Below cash | WATCH (3-month mean < 2.26) | KILL |
|---|---|---|---|---|---|---|
| AB, mean / half / no births | 3.94 | 3.29 / 3.28 / 3.28 | 3.22 / 3.19 / 3.16 | never in 60 months | never | never |
| AB-D (half-life 5.6 months), any pace | 3.08 | 0.66 | 0.15 | **2027-05** | month 3 (**2026-12**) | month 8 (**2027-05**) |
- 1x: AB-D below cash 2027-06; 3x: 2027-04. AB never falls below cash at any cost.
- The three birth paces give the same path to 0.06 bp/day: at 0.1 eligible listing a month, and with no coin under
  6 months in the estimation weeks (so a newborn carries no weight in the frozen estimator), births do not matter.
- **The answer:** births no longer feed the book, and ageing alone would leave it near 3.2 bp/day at 2x. What ends it
  is the shrinking of the gaps' persistent part in calendar time: if 2026's half-life (5.6 months) continues, the
  projected income crosses cash in May 2027 and the frozen kill rule fires then (WATCH from December 2026).

## The kill rule on the seen window (frozen; descriptive)
| Origin | 2026-05-01 | 06-01 | 07-01 | 08-01 | 09-01 | 10-01 |
|---|---|---|---|---|---|---|
| Projected 3-month 2x | 7.77 | 4.95 | 4.88 | 4.43 | 4.84 | 3.84 |
| State | OK | OK | OK | OK | OK | OK |
- Origins before May lack 13 book weeks (NO_DATA). On 2026-10-01 the rule reads OK at 3.84, above WATCH (2.26), while
  September alone earned 2.0: a 13-week window lags.

## T-FWD (frozen in gate0.json `tfwd_frozen`; read once on or after 2027-06-30T01:00Z)
- AB-D 2x path 2026-10..2027-06: 3.08, 2.65, 2.28, 1.99, 1.64, 1.43, 1.26, 1.12, 0.98 (mean 1.83); AB path 3.94..3.36
  (mean 3.58); persistence 3.38.
- **Monitor:** the AB-D and persistence 9-month means differ by 1.56 bp/day, under the 2.19 bp/day MDE80
  (power.json). H4 will be read and resolved (F1019), but a null will not separate the two paths.
- Seen before the freeze and outside this lane: R510's look 1 (2026-11-20..12-19, a different lane with measured
  costs) earned 3.97 bp/day net_book, closer to persistence than to AB-D's 2.65 / 2.28 for those months.

## First-principles card: did the answers hold?
1. **Source (segmentation plus risk transfer, HL's floor fixes the sign): partly.** The gap is persistent (signed D
   > 0 in every bucket) and the book is long Kraken in 60.5% of held coin-weeks (post hoc, 904 coin-weeks), so the
   floor's sign dominates without fixing it.
2. **Why large players leave it (capacity, two accounts): not contradicted, not tested directly.** Income sits in
   12-24-month coins; Kraken volume does not mark a durable gap (its single-cause label is negative).
3. **What kills it first:** (a) births have already stopped (1 eligible listing in 9.5 months; Kraken lists stocks
   and commodities); (b) arbitrage capital, proxied by other exchanges listing the coin, shows no signal; (c) the
   payer leaving, Kraken's open interest, is the one cause with out-of-time information; (d) the rule change (June
   2026) coincides with the calendar-wide fall, not modelled here. The best single warning stays the coin's own
   trailing gap (AUC 0.69), and the book-level warning is the income path itself (T3).
4. **Capacity:** S* 23-24 coins a week fill the 20 slots; about 8 deaths a month are replaced by coins already
   listed (first holds of left-censored coins and 42 revivals), not by births.
5. **Worst case:** not measurable here (no venue exit in a survivor-built panel).

## Forecasts (written at the freeze) and resolves
- F1012 (H1 PASS, p 0.45) -> 1 (resolve F1016). F1013 (H2, p 0.15) -> 0 (F1017). F1014 (H3, p 0.10) -> 0 (F1018).
- F1015 (H4, p 0.35) stays open; F1019 is its resolve at the forward read.

## Limits (what this does not show)
- **Survivorship:** R508's table and the panel hold coins alive in November-December 2026. Delistings inside the
  window are missing, so the hazard is a gap hazard and the worst case (a delisting) is unmeasured.
- **Kraken's funding** was not checked against a second source here (SEGMENT and R920: the history endpoint serves
  reserved rows; HL matched its API on 72/72 hours in SEGMENT). The book is the same rebuild as R926's (equal cells).
- **The projection's estimator** gives no weight to an age bucket empty in its window (newborns at the window's end);
  at 0.1 births a month this changes nothing measurable, and a faster listing pace would need a prior for young coins.
- **AB-D's half-life** comes from R923 and R883 on the same 2026 months, so its T3 row is contaminated and its
  forward path is a prior, not a fit.
- **Holdings and costs:** 7 / 14 / 21 bp per leg-side, not R510's measured costs; close accounting.
- The forward read was not run end to end on a synthetic root (its refusal and preflight are tested).
