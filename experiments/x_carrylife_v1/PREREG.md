# PREREG: x_carrylife_v1, the carry's lifetime: a birth-death model of CARRY_KHL's paying coins on Kraken + Hyperliquid

Freeze with `lab.prereg.freeze()` before any statistic of D by age, hazard or projection on real rows. After that this
file is never edited; a changed idea is a new lane.

- **Registry id:** R943
- **Owner (single writer):** Kiro, unit CARRYLIFE (branch kiro/carrylife, worktree /projects/sandbox/wt-carrylife)
- **Date registered (UTC):** 2026-12-25
- **Owner request (French, 2026-12-24/25):** know "until when" an edge keeps working; a dynamic that rests on a named cause, a kill rule tied to that cause (campaign/briefs/CARRYLIFE.md, docs/reviews/back_to_basics_20261224.md sections 3-5).
- **Track ids:** round R943 (one row, this folder; further tests are labels inside it); forecasts F1012-F1015 (this commit), resolve rows F1016-F1018 after the gate-0 read and F1019 after the forward read; methods M1360-M1364, M1365-M1369 unused and returned.
- **Registry row:** R943 is appended in this freeze commit as RUNNING / PENDING. Gate 0 runs once after this freeze; T-FWD stays open until the forward read in 2027.

## First-principles card (docs/reviews/back_to_basics_20261224.md section 5; FINDINGS reports whether each held)
1. **Source:** constraints and segmentation (EU clients on thin Kraken perps whose local flow moves Kraken's price away from the world's) and risk transfer (levered traders pay funding). Hyperliquid's 10.95%/yr interest floor fixes the sign: the book is mostly long Kraken, short Hyperliquid. Observable here: signed D by age bucket (T1).
2. **Why large players leave it:** capacity (97% of R508's return came from coins trading under $100k a day on Kraken) and the need for both a Kraken EEA derivatives account and Hyperliquid. Observable: Kraken and HL volume, the number of other venues listing the coin (T2 covariates).
3. **What kills it, and which observable warns first:** (a) Kraken stops listing coins its clients trade (births, from listing dates); (b) arbitrage capital arrives (a coin's gap closes faster: the hazard of death, other venues listing the coin); (c) the payer leaves (Kraken open interest and its 4-week change, R926's long/short z); (d) a rule changes (formula, floor: the radar's ALARM; Kraken's 2026-06-02 formula change is the one in the window). T2's single-cause labels measure which lead.
4. **Capacity:** from allocator v4.1; this lane adds S* (coins held per week) and how the book's income moves with births and deaths.
5. **Worst case:** a Hyperliquid failure (the allocator's 1-in-100), a Kraken delisting (R509's 3-day stale exit). The panel shows no venue exit in the window (see Disclosures), so this lane measures gap deaths, not delistings.

## What the author has seen before this freeze (disclosure)
- **Published lab results** read for this file: R508/R509 PREREGs; R923 (book 6.79 -> 4.31 bp/day at 2x from April 2026, half-life 5.1 months on full months, NW effective SD of the book's 2x net 14.51 bp/day, `experiments/x_stepdecay_v1/power.json`); R883 (half-life 6.1 months); R926 (z gauge, 180 entries, slots full every day); R920 (liquid 2024-2025 rebuild, V* $250k); R924/R878 (One Trading, Bitstamp gaps); R516 (listing-phase carry); KRAKENWHY (cross-coin compression of the gap). UNIT_RULES section 5 quotes R510's forward look 1 (2026-11-20..12-19: net_book 3.97 bp/day at measured costs, NW t 2.96, "funding falling at the end"): those days lie inside T-FWD's window. They can move the forecast F1015, not the frozen projection, which gate 0 computes with this file's code.
- **The brief's disclosure:** while checking the brief, the orchestrator saw that `tests/fixtures/kraken_contracts_20261221.csv` holds 8 listings dated 2026-10-01..2026-11-13 (a forward-window birth count). This lane reads only the fixture's listing dates before 1790812800000. The kill rule's parameters below are set by reasoning and by published numbers; none is a function of that count.
- **Seen by this author before the freeze (power.json, `scripts/run_x_carrylife.py power`, counts and dispersion only):**
  - Kraken panel: 186 symbols, 152 present at 2025-12-17, 34 new to 2026-09-25 (by month 2025-12: 1, 2026-01: 2, 02: 8, 03: 1, 05: 1, 06: 2, 07: 2, 08: 8, 09: 9). By R508's symbol rule (crypto, not in NOT_CRYPTO, listed on HL's main dex) **1** of the 34 is eligible (MON, 2025-12-22); the others are tokenized stocks, commodities, indices and coins HL does not list. While exploring I also printed the 34 names and their HL matches.
  - R508's 111-coin table: 106 coins have Kraken panel rows before the cut; **5 have none** (they may be listings after the cut: the table was built on 2026-11-17, so this is another post-cut count; it is not used).
  - No Kraken or Hyperliquid symbol's last row falls before the window's last week: no venue exit is observable (the panel itself looks survivor-built; deaths here are gap deaths).
  - Coin-weeks by age bucket on the 38 book weeks (listing dates only): 0-3 m 12, 3-6 m 48, 6-12 m 167, 12-24 m 1,244, 24+ m 2,554.
  - D's dispersion (no age): 4,023 coin-weeks, 106 coins, sd |D| 29.1 bp/day (28.99 within weeks), sd of coin-mean |D| 16.8, p99 |D| 119.6; sd of coin-mean log age 0.51.
  - Covariate coverage on the universe's coin-weeks (finite share): log OI 0.999, other venues 1.0, Kraken volume 1.0, HL volume 0.982, z 0.998. No covariate was related to D or to holdings.
  - A synthetic smoke test of T1-T3 on random arrays (no real outcome).
- **Not computed before the freeze:** R275's book on these rows, any holding, birth or death of the book, any statistic of D by age, the hazard, the projection, the kill path.

## Question
CARRY_KHL is R275's book (L14d th5% K20) on R508's 111-coin table, the lab's only measured edge. Its income decays (R923). What makes a coin's Kraken-HL gap appear and disappear, and how long does the book live given Kraken's listing pace? Which cause warns first, and what kill rule follows?

## Data (every row < 2026-10-01 = 1790812800000 ms, filtered at read time)
- **Funding:** `data/allvenue_funding/panel_funding_hourly.parquet`, venues kraken and hyperliquid (main dex: symbols without ':'), `guard` pass; pyarrow filters `hour` < cut and `settle_ms` < cut. The book reads R926's `read_panel` (rate = rate_per_hour x interval_h, t = settle_ms, `scripts/run_x_position.py`). D reads the same rows with `settled` true on both venues, matched on `hour`.
- **Prices:** pool daily bars (`data/allvenue_funding/{kraken,hyperliquid}/bars`, t < cut) through R877's `read_prices`.
- **Covariates:** Kraken analytics daily open interest and long-short-info (`data/kraken_analytics_20261222/daily/`, buckets ending at or before the cut, asserted); other venues: distinct exchanges in the panel (not kraken, hyperliquid, spot, dated or xperp series) with a row for the coin's asset in the week.
- **Listing dates:** `data/kraken_analytics_20261222/universe.csv` (`listed_ms`), else `tests/fixtures/kraken_contracts_20261221.csv` (only `listed_ms` < cut), else the coin's first Kraken panel row. Neither file's presence or `status` is used; Kraken's live instruments endpoint is never called.
- **Older history (L155, labels):** KRAKENHIST's 2024-01-01..2025-12-16 rebuild (`scripts/x_krakenhist_read.py` `recon_funding`, R920's frozen reconstruction) on coin-days admitted by its T0 (trailing 30-day median Kraken USD volume >= V* = $250,000), HL from the panel; One Trading and Bitstamp from `data/euperps_20261223` through R878's frozen loaders (`scripts/run_x_euperps.py`).

## Units and definitions
- **Unit:** coin-week; Monday 00:00 UTC weeks from 2025-12-22 (the first full week after 2025-12-17) to 2026-09-21 (the last full week before 2026-10-01), 40 weeks. Book weeks: weeks whose 7 days all have book rows, 2026-01-05..2026-09-21 (38); T1-T3 use book weeks.
- **Universe:** a coin-week is in the universe when both legs have panel rows spanning part of the week. A venue exit (a leg's last row before the week) is a death.
- **D_cw:** the week's mean of hourly 1e4 x 24 x (Kraken rate - HL rate) over matched settled hours, bp/day; NaN under 84 matched hours. **Signed D** = s x D with s = sign of the summed matched hourly (Kraken - HL) over the 14 days before the week's start (>= 168 hours), the side R275's rule would take (+1 short Kraken). Also |D|.
- **Age:** weeks (and months of 30.4375 days) since the Kraken listing at the week's start; buckets 0-3, 3-6, 6-12, 12-24, 24+ months.
- **Book:** R275's rule through R926's per-trade replay (`PosBook` mode 'r275', parity-checked day by day against R877's `run_book` = `lab.xfund.Book`), L 14, threshold 5%/yr, K 20, R508's table, day axis from 2025-11-01, w0 = `xfund.window_start`. Per coin and day: net = (gross - cost x legs) / (2K) x 1e4 bp/day of book capital, legs 2 at entry, 2 at exit or at the last row; the per-coin sum must equal the book's daily net (asserted). Costs 7 / 14 / 21 bp per leg-side (1x / 2x / 3x).
- **Contribution:** a coin's weekly sum of daily net / 7. **Held (alive):** the book holds the coin over at least one of the week's intervals. **Birth:** a coin's first held week, counted as an event only for coins whose first Kraken panel row is after 2025-12-18 00:00; coins present on 2025-12-17 are left-censored with delayed entry (no event). **Death:** after a held week w, no held week in w+1..w+4 with all 4 weeks observed (gap death), or a venue exit within w+1..w+4 before any held week; censored when fewer than 4 weeks remain. **Revival:** a held week after >= 4 unheld weeks (reported).
- **Eligible listing (the birth gauge):** a Kraken symbol first seen after 2025-12-18 whose base is not in R508's NOT_CRYPTO and whose name matches an HL main-dex coin by R508's symbol rule (`scripts/run_xfund_eea.py` `norm`, `lab.venues.hl_base`).

## T1, the age profile (gate 0)
- Per age bucket on the book weeks' coin-weeks in the universe: coin-weeks, coins, held share q, mean contribution when held g, unconditional per-coin net pi (1x, 2x, 3x), share of the window's income (the seen part of R508's window), mean |D| and signed D.
- **H1 (decisive):** the slope beta of |D| (winsorized at its pooled 99th percentile) on log(1 + age in weeks) with week fixed effects, standard errors clustered two ways by week and coin (Cameron-Gelbach-Miller, `lab.carrylife.twoway_fe_slope`). PASS when beta < 0 and the one-sided p (normal) survives Holm with H2 and H3 at 0.05.
- Labels: the same slope for signed D; **older history:** the same |D| slope on KRAKENHIST's admitted 2024-2025 coin-weeks; One Trading's and Bitstamp's |gap| against HL by 4-week blocks of venue age and of the coin's age on the venue.

## T2, the hazard (gate 0, out of time inside the window)
- At risk: held coin-weeks of book weeks with a determined outcome. **Fit:** weeks <= 2026-04-27 (outcomes observed before 2026-06-01). **Score:** weeks 2026-06-01..2026-08-24 (outcomes observed through 2026-09-27).
- Discrete-time logistic hazard, ridge 1.0 on standardized covariates (fit-sample median fill for missing values, then the fit mean and sd), intercept unpenalized. Baseline: the coin's trailing signed D (mean of weeks w-3..w). Full: baseline + log(1 + age weeks), log Kraken USD open interest at the week's end, its 4-week change, R926's long/short z at the week's end (90-day norm, >= 60 values), log1p mean daily Kraken USD volume, the number of other exchanges listing the coin, log1p mean daily HL USD volume.
- **H2 (decisive):** out-of-time AUC(full) - AUC(baseline) > 0, one-sided week-block bootstrap p (B 2000, seed 20261225, scoring weeks resampled) surviving Holm, and Brier(full) - Brier(baseline) < 0 (point estimate).
- Labels: each covariate alone with the baseline (out-of-time AUC and Brier differences, 500 draws): which cause leads. Counts of deaths by type, births, revivals, held coins per week.

## T3, the projection (gate 0)
- **Model AB (slot-aware renewal):** the book stays full (R508, R923, R926), so P_h = S* x sum_i q(b_i) g(b_i) / sum_i q(b_i) over the coins in the universe at the origin (ages + h - 0.5 months) and the expected births (pace per month, each cohort aged h - j + 0.5), `lab.carrylife.project`. q, g by age bucket and S* (coins held per week) at 2x from the estimation weeks. **Model AB-D:** AB x 2^(-(h - 0.5 + 1.495) / 5.6), 5.6 months = the mean of R923's 5.1 and R883's 6.1, 1.495 months = the centre of a 13-week window (a prior, not fit here).
- **Fit** on book weeks 2026-01-05..2026-05-25; origin 2026-06-01; births at the fit period's eligible-listing pace; months 2026-06..09. **Realised:** the book's daily 2x net averaged by month. **Persistence:** the book's mean daily 2x net over the 13 weeks before 2026-06-01.
- **H3 (decisive):** MAE(AB) - MAE(persistence) over the four months < 0, one-sided bootstrap p (7-day blocks resampled within each month, B 2000) surviving Holm. Label: AB-D (contaminated: its half-life was estimated on these months), 1x and 3x.
- **"Until when":** origin 2026-10-01, the kill rule's estimator (q, g, S* on the 13 latest book weeks, 2026-06-29..09-21), the coins in the universe in the last week, paces: the window's mean eligible-listing pace (eligible listings 2025-12-17..2026-09-30 / 9.46 months), half of it, none; AB and AB-D, 60 months, 1x / 2x / 3x. Reported: the first month a projected month is below cash, and the months until the kill rule's WATCH and KILL on the rolling 3-month mean of the 2x path.

## Kill rule (frozen here, set by reasoning, not by fit)
- **State:** KILL when the projected income falls below the cash hurdle at 2x costs for two consecutive months (sticky); WATCH when it is below twice the hurdle; OK otherwise.
- **Parameters:** hurdle 1.13 bp/day (3-month T-bill, docs/reviews/yields_20261203.md); costs 14 bp per leg-side; WATCH multiple 2; 2 consecutive months; updated on the first day of each month 00:00 UTC with the full weeks ending by then; projected income = the mean of model AB over the next 3 months (a quarter, R509's look interval) with no decay prior; q, g, S* re-estimated on the 13 latest full book weeks (one quarter: at a 5.6-month half-life its centre lags 1.5 months, a 17% level gap, against 31% for 26 weeks; the 13-week mean's SE is 1.52 bp/day from R923's NW SD, so a true level of 4 bp/day falls below cash in a given month with probability 3%, a true level of 2.26 with 23%, and two consecutive months guard that); coins in the universe in the last full week; births at the eligible-listing pace of the 6 months before the origin; age buckets as above.
- On the seen window the rule is evaluated at 2026-03-01..2026-10-01 (states before 13 book weeks exist are NO_DATA) and reported.

## T-FWD (decisive for the model; read once on or after 2027-06-30T01:00Z)
- **Window:** 2026-10-01..2027-06-29 decision days (last close and settlement 2027-06-30 00:00), weeks 2026-10-05..2027-06-21, months 2026-10..2027-06.
- **Data:** R509's forward root (`data/xfund_eea_fwd`, carrylane layout) spliced to seen pool rows from 2026-08-15 for the lookback and the guard (as R877 and R923 read it), R508's table, the same book (no positioning needed). A preflight before the marker requires both venues with >= 75% of the table's symbols reaching 2027-06-29; otherwise exit 3 and nothing is written.
- **Frozen at gate 0** (results/gate0.json `tfwd_frozen`): the AB and AB-D 2x paths at the mean pace for 2026-10..2027-06 and persistence (the mean daily 2x net of the 13 weeks before the cut).
- **H4 (decisive):** MAE(AB-D) - MAE(persistence) over the nine monthly 2x means < 0, one-sided bootstrap p <= 0.05 (7-day blocks within months, B 2000). Label: AB against persistence.
- Reported: births (table coins first listed after the cut, first held weeks), deaths by type, revivals, the net at 1x / 2x / 3x, and the kill rule's monthly states at origins 2026-10-01..2027-07-01 (the estimator on the seen book weeks followed by the forward weeks; births pace from gate 0's eligible listings and the forward listings in R509's table, a lower bound on Kraken's pace because R509's table is frozen).
- **Power:** R923's NW SD gives an SE of 0.88 bp/day for a 272-day mean: H4 has 80% power only when the frozen AB-D and persistence 9-month means differ by more than 2.19 bp/day. If gate 0's frozen paths differ by less, T-FWD is a monitor (FINDINGS says so).

## Power (power.json; dispersion and counts only)
- H1: MDE80 about 8.0 bp/day of |D| per log-week of age (coin means as units, the total sd of coin-mean |D| as a conservative residual sd).
- H2: with 10-40 scoring deaths, AUC 0.65 and a correlation of 0.5 between the two models' AUCs, MDE80 of the AUC difference 0.12-0.24 (Hanley-McNeil). Few events: a null H2 is weak evidence.
- H3: SE of a 4-month mean 1.31 bp/day: 80% power needs the AB and persistence forecasts to differ by more than 3.27 bp/day; otherwise H3 is reported as underpowered.

## Multiplicity and trials
- Holm over H1, H2, H3 at 0.05 (gate 0); H4 alone at 0.05 (forward).
- Trials 32: T1 9 (H1, profile at 3 costs, gap by bucket, signed slope, KRAKENHIST slope, One Trading and Bitstamp profiles), T2 8 (H2, 7 single-cause labels), T3 5 (H3, AB-D, three cost rows), until-when 6 (2x: AB and AB-D at 3 paces), the seen kill path 1, T-FWD 3 (H4, AB label, kill path). Program trials before 9,789,724, after 9,789,756.

## Forecasts (outside view, written before the freeze; `registry/forecasts.csv` in this commit)
- F1012 = P(H1 PASS) = 0.45: older Kraken listings are the liquid majors; with week effects and coin clusters the MDE is large.
- F1013 = P(H2 PASS) = 0.15: few deaths in the scoring weeks.
- F1014 = P(H3 PASS) = 0.10: the fall began in April (R923), so a profile from January-May overshoots June-September, and persistence sits closer.
- F1015 = P(H4 PASS) = 0.35: the decay may continue (R510's look 1 is below R508's level) or stabilize, and power needs a 2.19 bp/day gap.

## Order
1. This file, frozen with `lab.prereg.freeze`, committed with F1012-F1015, the R943 RUNNING row, M1360-M1364, the denylist rows and R943 in `scripts/kiro_forward_reads.py`.
2. `python scripts/run_x_carrylife.py gate0`, once (marker `results/.read_started`; a crash before `gate0.json` exists may be resumed with `--resume-after-crash`, appended to the marker and disclosed).
3. FINDINGS, the review, resolve rows F1016-F1018 (of F1012-F1014).
4. On or after 2027-06-30T01:00Z: `python scripts/run_x_carrylife.py forward --root data/xfund_eea_fwd --layout carrylane`, once; resolve F1019 (of F1015).

## Not checked before the freeze
- Kraken's funding against a second source for the thin coins (R920 rebuilt only liquid coin-days); Kraken's settlement-hour convention (SEGMENT: +-1 h).
- Survivorship: R508's table and the panel hold coins alive in November-December 2026, so delistings inside the window are missing and the hazard is a gap hazard only.
- That R509's forward root survives to 2027-06-30 (Actions cache; STEPDECAY and POSITION handoffs).
- The forward read end to end on a synthetic root (only its refusal and its preflight are tested).

## Inputs
| File | sha256 |
|---|---|
| `lab/carrylife.py` | 47ba352818b23e68f15f24987acc657cf1f242950bc6708d673571328b1156ad |
| `tests/test_carrylife.py` | f5b62f3abbfa53f1f14927c4976f7674fb5955389c82d4a841a8762b36c88cb0 |
| `scripts/run_x_carrylife.py` | 0db8c3fc476fd188c7f8c5295fc2617501b35c9ec43532d233211cd611ca3e6c |
| `experiments/x_carrylife_v1/power.json` | 2187a12a8e1eb53984fc1279ca51da879dea2f437f02205f1c559866823c2a7f |
| `scripts/run_x_position.py` | 7efb51d29a4997ed73e8eeedc363ca4c654fb1bd952e937d4e99ceeb19187072 |
| `scripts/run_x_shortsel.py` | 0a655185dd9883cf1b4c962c1ba3cb1865a503175f658301c75348a3d7eb11cd |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
| `scripts/run_xfund_eea.py` | 4749ebbdca13106471c4f582e7b59a4e3f0ac893c388d46181e07615d618f9e5 |
| `lab/venues.py` | ff6d80e23b337ee3c26ae44c718ba5893fb8e988fd23753631ddedd28b03e820 |
| `scripts/x_krakenhist_read.py` | 39fc372aab65caf269831573decf0dad76fdd0d4963e08a2daa3eb38bc50b010 |
| `scripts/run_x_krakenhist.py` | 7dc5f4e8174cb63c2cfdb270b8d23a18edd26b1d329838559cc2d0193c2a8e6a |
| `lab/krakenhist.py` | 79757c04b20d6cd27fa18e5d9d046f671b665996bd2e4b66bfe4c3a89b9955d3 |
| `scripts/run_x_euperps.py` | d195e831c07d97cb37af5c3f016c4ea42cd73958bf22e6b3ebdb57ef355c6e1b |
| `experiments/xfund_eea_v1/symbols.csv` | cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0 |
| `tests/fixtures/kraken_contracts_20261221.csv` | 5bcbc499f074264ed4576aa7eb998f2d24e5750f720f338e0f675d8284cfccb2 |
| `experiments/x_stepdecay_v1/power.json` | 41b63b31f50380b2379ed373a3f59a5792d432e9ffb9149072a22346055fbcf3 |
| `experiments/x_krakenhist_v1/results/summary.json` | cb365230b23f3bc5fb7cd577e7b30b63def02b8c32dedc416bfd2099130390ba |
| `docs/provenance/allvenue_funding.json` | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| `docs/provenance/kraken_analytics_20261222.json` | 4d468d4b98a2fdec760896fef2cbf56ea96086ee5829c5b10e9da907d052f2c0 |
| `docs/provenance/kraken_hist_20261223.json` | ceb8558d8dde875ad1c45224278b2d2fc8e59243755a4dfd15a655e4eaf933f2 |
| `docs/provenance/euperps_20261223.json` | e08cea117469bda2ce2045992827d129a31980827bc4b9f40cc6abe6d285d995 |
- `data/kraken_analytics_20261222/universe.csv` (sha256 d6bb345884f78facbbefc74882f79c091dd433887a66dc9515ceca0db0939e68) is a pooled data file, recorded here and in its provenance, not tracked by git.
