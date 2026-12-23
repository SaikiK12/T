# PREREG: x_position_v1, does Kraken's long/short account count predict the carry gap D and pick CARRY_KHL's side? (H-POSITION, K35)

Frozen with `lab.prereg.freeze()` after the power step and before any statistic that links positioning at time t to D
after t. After that this file is never edited.

- **Registry id:** R926
- **Owner (single writer):** Kiro unit POSITION (wave 12), branch `kiro/w12-position`
- **Date registered (UTC):** 2026-12-23

Tests T1-T3 are labels inside the one registry row R926. Methods: M1316 (predictive slope), M1317 (side rule).
Candidate: MENDELEEV2 round 2, K35 (`research/discovery/edge_candidates.csv` row K35, rank 8).

## Question
H-POSITION: Kraken's captive EEA clientele moves slowly and its head-count imbalance sets the local price, so (T1)
today's log(long accounts / short accounts) on a Kraken perp predicts D = Kraken minus Hyperliquid funding over the next
week beyond D's own trailing 14-day mean, with K35's sign (more short accounts than usual, higher D), and (T2, T3) a
side rule that uses positioning enters fewer gaps that are about to flip and earns more than R275's book on the same days.

Why now: R895 P3 (`experiments/x_shortcon_v1/FINDINGS.md`) found, contemporaneously and pooled across coins, that the
log long/short account ratio falls 0.013 log points per bp/day of D (t -4.89): short accounts multiply where Kraken longs
pay more. EDGESURVIVAL (`docs/reviews/edge_survival_20261222.md:143`) found that the carry loses its money at entry.

## Universe
- T1: R508's 111-coin CARRY_KHL table (`experiments/xfund_eea_v1/symbols.csv`) intersected with the coins whose Kraken
  analytics are held (`data/kraken_analytics_20261222/universe.csv`): 106 coins. PF_ACEUSD, PF_PEOPLEUSD, PF_PIXELUSD,
  PF_PNUTUSD and PF_USUALUSD have no analytics (the analytics universe is the 2026-12-21 listing: survivor-only).
- T2, T3: all 111 coins, K = 20 (R275's L14d th5% K20, as R508 runs it). A coin without positioning always follows R275.

## Data (seen rows only; nothing at or after 2026-10-01 00:00 UTC)
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet`, venues kraken and hyperliquid, guard pass, HL main dex
  (no ":" symbols), filtered in pyarrow at read time on **both** `hour` < 1790812800000 and `settle_ms` < 1790812800000
  (R924's finding). For `lab.xfund` the settlement time is `settle_ms`; the rate is rate_per_hour x interval_h.
- Prices: `data/allvenue_funding/<venue>/bars/<symbol>.parquet` daily bars, `t` < cut in pyarrow (R877's reader).
- Positioning: `data/kraken_analytics_20261222/daily/long-short-info/<PF_symbol>.json` (R862's panel; provenance
  `docs/provenance/kraken_analytics_20261222.json`). Its files hold only buckets that end at or before the cut
  (fetch-time cut); the reader asserts it.
- Checks done before the freeze (no link of positioning to later D):
  - the daily bucket equals the hourly bucket at its 23:00 hour on 4 coins x 304 days (100%), so a daily value is
    complete by the bucket's end;
  - T3 feasibility probe (`scripts/x_position_probe.py`, `probe/probe.json`, raw bodies with sha256): the endpoint
    serves daily history from 2023-05-31 and hourly history from at least 2025-06-01; 87 of 87 re-served daily buckets
    (2023-05/06 BTC, 2026-09 SOL and BTC) are identical to R862's stored values. Every request ended before 2026-10-01.
    So positioning for the forward window can be fetched at the read; **no recorder is written**.

## Definitions and point-in-time availability
| Feature | Parents | Units | Window / close rule | Known at | Missing rule |
|---|---|---|---|---|---|
| D (daily) | Kraken, HL hourly rates | bp/day of notional, paid by longs | funding hours starting on UTC day c (settled in (c, c+1]); >= 20 rows per venue | c + 1 day | day dropped |
| D winsorized | D | bp/day | clipped at pooled 1st/99th percentiles of 2026-01..09 coin-days (-88.37, +159.47; outcome only) | - | - |
| lsr | longCount, shortCount | log points | daily bucket [d - 1 day, d): log((L + 0.5) / (S + 0.5)) | instant d | none |
| z | lsr | sd units | (lsr(d) - mean) / sd (ddof 1) of the 90 daily values before d, >= 60 present, sd > 0 | instant d | no z: rule follows R275 |
| side s | R275's candidate | +1 short Kraken / long HL (Kraken's trailing 14-day funding higher), -1 long Kraken | `lab.xfund` window (d - 14, d] | instant d | - |

## T1, prediction (decisive at gate 0)
- Coin-week panel. Decision instants E = Mondays 2026-01-05 .. 2026-09-21 00:00 UTC (38 weeks; the last outcome week
  ends 2026-09-28). y = mean D over days E .. E+6 (>= 6 days). Control c14 = mean D over the 14 days before E (>= 12).
  x = lsr known at E. Winsorized D in y and c14.
- Model: y on x and c14, coin fixed effects (within transformation), CR1 errors clustered by decision week, FE in the dof.
- **PASS iff b_x < 0 and t <= -2** (K35's sign: fewer long accounts per short account at E, higher D next week).
  REVERSED iff b_x > 0 and t >= 2. NULL otherwise. Effect also reported per within-coin sd of x.
- Labels (not decisive): T1a raw D; T1b coin and week FE; T1c adds c7 (mean D of the 7 days before E) and c1 (D on the
  day before E); T1d z instead of lsr; T1e the two halves (decisions before / from 2026-06-01, Kraken's formula change);
  T1f clustered by coin instead of week.

## T2, money (label at gate 0)
- Books (`lab.xfund` unchanged through a subclass in `scripts/run_x_position.py`; seen days 2025-12-31 .. 2026-09-29,
  the axis from 2025-11-01, as R877):
  - `r275`: R275's book, K 20 (parity with `lab.xfund.Book` checked: identical gross and legs on all 273 days);
  - `skip1` (**primary rule, M1317**): at each entry decision, a candidate whose positioning disagrees with its trailing
    sign (s x z >= 1) is not entered that day; the slot goes to the next widest candidate; exits are R275's;
  - `flip1` (label): a disagreeing candidate is entered with its legs swapped and held 7 days;
  - `skip05` (label): skip at s x z >= 0.5.
- Costs per leg-side: 7/14/21 bp (1x/2x/3x) and 18 bp (`m18`, R510's measured Kraken cost on every leg). Net per unit
  of book capital (2 legs x K) per day, R275's formula; per deployed capital-day as a label.
- Cells: each rule minus `r275`, day by day on the same days, week-clustered t; windows whole, 2026, 2026-07..09.
- Entry losses: per trade, the net of its first 7 intervals including the entry legs (and the exit legs when it closes
  by day 7), per unit of pair capital, by book; and R275's own trades split by the flag at entry (flagged vs
  unflagged: first-7-day net, whole-trade net, share whose entry side is contradicted by D's mean over days 0-6).
- Read: support for M1317 at gate 0 needs `skip1 - r275` > 0 at 2x with t >= 2 **and** flagged R275 entries' mean
  first-7-day net below the unflagged entries'. It is a label: no money decision comes from seen data.

## T3, forward (decisive for money)
- Window: decisions 2026-12-24 .. 2027-06-29, both books empty at 2026-12-24, funding and prices from R509's forward
  root (`data/xfund_eea_fwd`, layout carrylane, rows from 2026-11-01) or its rebuild with `lab.carrylane`
  (`campaign/handoffs/SHORTSEL.md`, question 1); positioning fetched once at the read
  (`scripts/run_x_position.py forward-fetch`, since 2026-09-01, every request `to` < 2027-06-30 00:00, raw bodies
  hashed), then `forward`. Both refuse before 2027-06-30T01:00Z; `forward` refuses a second read.
- **PASS iff `skip1 - r275` at 2x (14 bp) > 0 with week-clustered t >= 2 and `skip1`'s own 2x net > 0.** Labels:
  flip1 and skip05 at 2x, skip1 at m18, skip1 entry-window net.

## Power (power.json, computed before the freeze; no statistic linked positioning at t to D after t)
- T1: n 4,016 coin-weeks, 106 coins, 38 weeks. Residual sd of y on coin FE + c14 15.96 bp/day; of x 0.298 log points
  (within-coin sd 0.322). Week ICC y 0.018, x 0.050, Moulton deff 1.10. **MDE80 2.48 bp/day per log point = 0.74
  bp/day per within-coin sd of x.** Power 0.96 at the edge table's 0.99 bp/day per sd, 1.00 at K35's 2.
- T2/T3: placebo books with an AR(1) z independent of D (phi 0.83 = the real z's lag-1 autocorrelation), 100 draws:
  `skip1 - r275` week SE 0.35 bp/day on the 273 seen days (MDE80 0.97), 0.21 over 188 days (**T3 MDE80 0.58 bp/day**);
  flip1 0.47 / 0.38 (MDE80 1.31 / 1.07). Power of T3 at 0.3 / 0.5 bp/day: about 0.30 / 0.67.
- Scale: 14 of R275's 180 seen entries are flagged at z >= 1 (27 at 0.5). R275's trades' first-7-day net has sd 243 bp
  of pair capital (whole trade 407); flagged-minus-unflagged MDE80 189 bp. If skipping saved one MDE per flagged entry,
  the book would gain about 0.47 bp/day. T3 can only see a large effect; a FAIL with a positive point estimate is a
  monitor reading.

## Seen before the freeze (disclosure)
- R275's book level on these days (2x 5.75 bp/day, t 6.5; R508/R877 published the same book), its trade count (180),
  the count of `skip1` trades (186, printed by a timing run; no P&L of it computed), the flag counts above, outcome-only
  dispersions, the slope of y on c14 (0.28, outcome only), the slope of x on c14 (-0.009, D before E only).

## Multiplicity
- Trials: 37 = T1 8 (primary + T1a-T1f, halves 2) + T2 24 (3 rules x 4 costs whole window 12, 3 rules x 2 windows at
  2x 6, entry-window net 3, flagged-minus-unflagged 2, flip share 1) + T3 5 (decisive 1, labels 4).
- Program trials before this lane: 9,787,526 (`registry.program_trials()`).

## Forecasts (written in the freeze commit, registry/forecasts.csv)
- Prior that positioning predicts next-week D beyond its trailing mean with K35's sign at >= 0.74 bp/day per sd: 0.25.
  R895's link is pooled and contemporaneous; within a coin, the arrow may run from D to positioning (funding harvesters
  go short where Kraken longs pay, which would predict the opposite sign), and account counts are small (median 74
  accounts per coin). Carry family decided pass share 0.45 (`scripts/base_rates.py --family carry`), overstated here.
- F938: T1 PASS, p 0.25. F939: T2 `skip1 - r275` at 2x, whole window, point estimate > 0, p 0.45. F940: T3 PASS,
  p 0.07. F941: T2 flagged R275 entries' mean first-7-day net at 2x below the unflagged entries', p 0.55.

## What a result changes
- T1 PASS: positioning is a predictor of the gap; M1316 joins the carry's state gauges. NULL: Kraken's head counts
  follow the gap rather than lead it; keep R275's trailing mean. REVERSED: the harvester reading.
- T3 PASS: the positioning skip joins CARRY_KHL's entry rule for a paper book. FAIL: R275's side stays.

## Implementation
- `scripts/run_x_position.py run` verifies this file's sha256 first, refuses a second read (`results/.read_started`),
  writes `results/summary.json`, `panel.csv`, `daily.csv`, `trades.csv`; `forward` writes `results/forward.json`.
- Known-answer tests: `tests/test_x_position.py` (lsr and z by hand, the disagreement rule, entry and trade money
  formulas with signs, an exact FE slope, T3's rule, skip/flip/r275 books on a one-coin universe, the forward read end
  to end on a synthetic root with hand-computed nets, and the forward fetch's refusal and cut).
- Input sha256 at freeze: `scripts/run_x_position.py` 7efb51d29a4997ed73e8eeedc363ca4c654fb1bd952e937d4e99ceeb19187072,
  `tests/test_x_position.py` fbfbef9074fb35d0de7cc98952337f6a33977cf20858c78695e52668bd12c079,
  `scripts/x_position_probe.py` f08e63ed86ac210df5d3df3637377fae7e308cf7f7dae0a68452f02c2470b383,
  `scripts/run_x_shortsel.py` 0a655185dd9883cf1b4c962c1ba3cb1865a503175f658301c75348a3d7eb11cd,
  `scripts/fetch_kraken_analytics.py` e80ad4698dea469d922720bb69bef5b5539324069dfdd8386611970ef8df02bc,
  `lab/xfund.py` d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d,
  `lab/prereg.py` 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508,
  `experiments/xfund_eea_v1/symbols.csv` cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0,
  `docs/provenance/kraken_analytics_20261222.json` 4d468d4b98a2fdec760896fef2cbf56ea96086ee5829c5b10e9da907d052f2c0,
  `experiments/x_position_v1/power.json` 0ad64d4df069149daaf81bd89a9fd1395cf63c8b273568cb82c94d0869ceb4aa,
  `experiments/x_position_v1/probe/probe.json` 379d0c2e8d242622c94ed3c609500ca3b2243aa7420cc4252a6bc7ae31d580c3.
