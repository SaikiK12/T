# PREREG: x_stepdecay_v1, is CARRY_KHL's 2026 compression a step at Kraken's 2026-06-02 funding formula change (H-STEP)?

Freeze with `lab.prereg.freeze()` before any statistic split at 2026-06-02. After that this file is never edited.

- **Registry id:** R923
- **Owner (single writer):** Kiro unit STEPDECAY, branch `kiro/w12-stepdecay`
- **Date registered (UTC):** 2026-12-23

Methods: M1307 (new: break model for a dated venue rule change, interrupted time series with a level shift and a slope
change, Monte Carlo calibrated errors, donut for trailing windows, placebo-date rank), M1308 (new: the frozen forward
read of the step-versus-decay forecast of a carry book). Forecasts F916-F919 are written to `registry/forecasts.csv`
in the freeze commit. Tests T1-T3 are labels inside the one registry row R923. Lane family `carry`. Paper only.

## Question
CARRY_KHL (R275's book on Kraken PF_ perps against Hyperliquid perps, R508 `experiments/xfund_eea_v1`) earns the
level gap D = Kraken minus Hyperliquid funding. The gap compressed through 2026 (R895 P4: cross-coin SD of D on the
`only_k` coins 28.0 -> 10.7 bp/day; R894: flow-term SD 32.5 -> 11.7; R883 SEGMENT: half-life 6.1 months on R508's
monthly net, `experiments/x_segment_v1/FINDINGS.md:65`). The allocator reads that as a smooth decay.

Fact (R920's frozen PREREG, branch `kiro/w12-krakenhist` commit bd4188751, `experiments/x_krakenhist_v1/PREREG.md`,
Step 1): Kraken's PF_ hourly rate is the hour's average premium / n, capped, with **n = 24 and cap 0.25%/h before
2026-06-02 and n = 8 and cap 0.5%/h from 2026-06-02** (spec captures; the published rate's pooled slope on the mark
premium jumps from 0.71-0.86 to 1.70-2.22 on the 30 largest coins; `docs/archive/kraken_funding_check_20261208.md:27`
dated the cap change). One Trading changed its own rule on 2026-09-24 (R566; not a Kraken or HL input here).

**H-STEP:** a rate three times more sensitive to the premium makes holding a premium three times more expensive, so
arbitrage pulls Kraken's perps to the index harder; the 2026 compression of the gap is mainly a level shift at
2026-06-02, not a smooth decay. Then the forward expectation is the post-change level. Otherwise the half-life stands.

## Units, sign and data (seen rows only, every read filtered at read time)
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet`, venues kraken and hyperliquid (main dex, no ':'),
  guard pass, `hour` in [2025-12-17, 2026-10-01) in the pyarrow filter (`hour` < 1790812800000). `hour` is the start
  of the hour the rate applies to (settle_ms = hour + 1 h); all intervals are 1 h. Daily funding = 1e4 x sum of the
  day's hourly rates on days with >= 20 rows (bp/day, paid by longs).
- D = Kraken minus HL daily funding, bp/day, per pair of `experiments/xfund_eea_v1/symbols.csv` (111 pairs; 106 have
  both series), clipped at R895's frozen pooled 1st/99th percentiles (-87.76, +159.20).
- Premium: INDEXGAP's Kraken charts v1 1h candles (`data/index_gap_20261223/kraken_{mark,spot}_1h`, 111 contracts,
  2025-12-17..2026-09-30; its provenance records 0 rows at or after 2026-10-01 and the script asserts it per file).
  p = 1e4 x ln(OHLC4 mark / OHLC4 spot) per hour (R920's chosen proxy); daily mean premium on days with >= 20 hours.
- Prices for the book: `data/allvenue_funding/{kraken,hyperliquid}/bars` daily bars, t < 2026-10-01 (R877's readers).
- Second-source check done before the freeze (`power.json`): the close of Kraken's 23:00 mark candle against the
  pool's Kraken daily trade-bar close at the same instant, January 2026, pair-days with >= $100k volume: 2,094
  pair-days on 90 pairs, median |difference| 5.7 bp, p90 31.6 bp, log correlation 0.9999998 (the mark tracks the
  traded price; the spread is the premium being measured). The panel's funding rows are Kraken's and HL's own
  published values (R508, R877 parity).

## The daily series (day = UTC date)
- **S1, the persistent gap (decisive):** per pair the trailing 14-day mean of D (>= 10 valid days), absolute value,
  mean over pairs (days with >= 30 pairs): the gap R275's rule sees (its own L14 signal). 278 days 2025-12-27..
  2026-09-30. Why not the daily |D|: SEGMENT P3 found the daily |gap| dominated by day-to-day noise, and the formula
  change triples the pass-through of hourly premium noise into Kraken's rate, so a daily |D| measures noise as well
  as the persistent gap the book earns.
- **S1b, daily |D| (label, the brief's literal series):** mean over pairs of |D| per day (>= 30 pairs).
- **S2, the premium dispersion (decisive, the mechanism):** mean over pairs of |daily mean premium| (bp), >= 30 pairs.
- **S3, the HL control (label, used in T1's verdict):** S1's construction on HL's own daily funding (|trailing 14-day
  mean HL funding|), the same pairs: HL had no rule change; a step in S3 at the event means market-wide calm.

## The break model (M1307, `lab/stepdecay.py`)
- y_d = a + b tau_d + c P_d + d (tau_d - tau_E) P_d + e_d, tau in days, P_d = 1[d >= 2026-06-02]. OLS.
- Donut: S1 and S3 leave out days 2026-06-02..06-14 (13 days whose trailing windows straddle the event); S2 and S1b
  none. The same donut at every placebo date.
- **Errors: Monte Carlo calibrated.** Newey-West (Bartlett, lag 21) understates the true sampling SD of c on these
  persistent series: in `power.json` (AR(1) noise with each series' whole-window detrended phi and innovation SD, no
  break, 200 draws) NW t <= -2 occurs in 22.5% (S1), 10% (S2), 23% (S3) and 9.5% (S1b) of draws instead of 2.3%. So
  the t of b, c and d used by the rules is coefficient / the Monte Carlo SD of that coefficient (frozen in
  `power.json`: `true_se_b`, `true_se_c`, `true_se_d`). The NW t is reported as a robustness label.
- **Placebo:** the same fit at every date E' of the series with |E' - E| >= 30 days and >= 30 fitted days on each
  side; one-sided p = (1 + #{c(E') <= c(E)}) / (1 + #placebo dates); the event's rank from the most negative.
- **"Mainly a step" (STEP) for a series, all four:** (i) c < 0 with calibrated t <= -2; (ii) the level shift explains
  more of the January-to-September fall than the pre-event trend extrapolated: -c > -b x 243 days (2026-01-15 ->
  2026-09-15); (iii) the post-event slope is not more negative than the pre-event slope beyond noise: calibrated t of
  d > -2; (iv) placebo p <= 0.10. Otherwise STEP_UP (c > 0, t >= 2), SMOOTH (b < 0, t <= -2) or NONE, in that order.
- The fitted fall from 2026-01-15 to 2026-09-15 is reported split into pre-trend (-b x 243), level shift (-c) and
  slope change (-d x 105), with the observed 30-day January mean and September mean.

## Tests and frozen decision rules
- **T1, decisive at gate 0 (seen rows 2025-12-17..2026-09-30).** S1 and S2 classified as above; S3 classified the
  same way. **STEP_FORMULA** (H-STEP supported) if S1 and S2 are STEP and S3 is not; STEP_MARKET if all three are
  STEP (market-wide calm, not the formula); STEP_GAP_ONLY if S1 is STEP and S2 is not; **NOT_STEP** otherwise (the
  half-life model stands for the allocator). Labels: S1b's fit and class; every class recomputed with NW t.
- **T2, the money: labels at gate 0, decisive forward.** R275's book unchanged (`lab.xfund` through R877's frozen
  helpers in `scripts/run_x_shortsel.py`): R508's 111 pairs, K 20, L14d, entry 5%/yr, exit 2.5%/yr, identity guard
  30 days >= 0.9 on >= 20 days; one replay from 2025-11-01 (first book day 2025-12-31, last 2026-09-29, 273 days);
  net per capital-day = (gross - cost x legs) / (2 x 20), costs 7 / 14 / 21 bp per leg side (1x / 2x / 3x).
  - Gate-0 labels: mean net before (decision days < 2026-06-02) and after (2026-06-02..09-29), Newey-West lag 10,
    and after minus before (OLS on an after dummy, NW lag 10) at 1x/2x/3x; the monthly path at 2x; the half-life of
    the rebuilt monthly 2x path (OLS of ln net on the month index over months > 0); the break model on the book's
    daily 2x net (NW lag 10, no donut). Against cash 1.13 and the stake bar 1.52 bp/day.
  - **N_post** = the mean 2x net over the 120 post-event decision days 2026-06-02..2026-09-29 (gate 0, written to
    `results/summary.json` as `T2_gate0.N_post_2x`).
  - Two frozen forecasts of the forward mean as shares of N_post: the step model, **s_step = 1** (the level holds);
    SEGMENT's decay, **s_decay = 0.49599** = mean of exp(-lambda t) over the 272 forward decision days over its mean
    over the 120 post days, lambda = ln 2 / (6.1 x 30.4375 days) (`lab.stepdecay.decay_share`).
  - **T2 decisive (forward):** the same book on decisions 2026-10-01..2027-06-29 (272 days, last close 2027-06-30
    00:00), lookback and guard history from the pool's seen rows 2026-08-15..09-30 spliced to the forward root's
    rows >= 2026-10-01, the book starting empty on 2026-10-01. **PASS** (the step forecast wins) if N_fwd at 14 bp
    >= (s_step + s_decay) / 2 x N_post = **0.74800 x N_post**, the midpoint of the two forecasts; **FAIL** otherwise;
    **UNDECIDABLE** if N_post <= 0. Why the midpoint and not N_fwd >= 1 x N_post: under a true step a full-level rule
    passes only half the time; the midpoint gives equal error rates under the two models (Power).
  - Labels: N_fwd at 7 and 21 bp, NW t; "full hold" N_fwd >= N_post; "faster than the decay" N_fwd < s_decay x
    N_post; realised share N_fwd / N_post; against cash and the stake bar.
  - Read on or after 2027-06-30T01:00Z, once (`results/.forward_read_started`), by
    `scripts/run_x_stepdecay.py forward --root <root>`, which verifies this file first and refuses earlier. Data:
    R509's forward root (`data/xfund_eea_fwd/{kraken,hyperliquid}/{prices,funding}/<symbol>.parquet`, Actions cache
    of `.github/workflows/claude-carry-paper.yml`) or a rebuild of the same layout from the public APIs between
    2027-06-30 and 2027-09-30 (`campaign/handoffs/SHORTSEL.md`, question 1). No new recorder, no Kraken request now.
- **T3, label.** The funding-to-premium slope by day: pooled OLS per UTC day (>= 200 hour-pairs) of 24 x the
  published Kraken rate (bp/day) on the premium (bp) of the candle starting one hour before the panel hour (R920's
  lag 0), on the 30 pairs with the largest median Kraken daily USD volume over 2025-12-17..2026-09-30. Reported: the
  slopes 2026-05-26..06-09, the monthly means, and the ratio of the mean slope on [E, E+30 d) to [E-30 d, E)
  ("about threefold" if the ratio is in [2, 4]). HL has no premium series held; its control is S3 in T1.
- **Lane verdict (R923 row):** RUNNING / PENDING until T2 is read; the gate-0 numbers go in the row's note. At the
  read: PASS if T1 is STEP_FORMULA and T2 PASS; PARTIAL if exactly one of them holds; NULL otherwise.

## Power (`scripts/run_x_stepdecay.py power` -> `power.json`, before this file; whole-window statistics only)
| series | days | whole-window mean | detrended phi | MC SD of c | NW median SE of c | MDE80 of c |
|---|---|---|---|---|---|---|
| S1 persistent gap, bp/day | 278 | 7.79 | 0.962 | 1.35 | 0.49 | 3.84 |
| S2 premium dispersion, bp | 288 | 7.55 | 0.848 | 1.35 | 0.88 | 3.83 |
| S3 HL control, bp/day | 279 | 3.36 | 0.972 | 1.29 | 0.50 | 3.66 |
| S1b daily abs D, bp/day | 287 | 13.11 | 0.669 | 1.61 | 1.14 | 4.57 |

- S1's MDE80 (3.84 bp/day) is about the whole January-to-September fall of the same statistic that SEGMENT P5 reported
  over all coins (10.5 -> 6.4, a fall of about 4.1): **T1 detects a step only if nearly all of the fall happened at
  the event.** A smaller step is a weak null, not evidence of smoothness; the placebo rank is reported either way.
  S2's MDE80 is about half of its whole-window mean. The AR(1) phi includes any step (it is not split), so the
  calibrated SEs lean against STEP.
- T2: the whole-window 2x net of the rebuilt book is 5.70 bp/day (NW t 6.49, 273 days, 176 trades; seen before this
  file, not split); NW-effective daily SD 14.51 -> SE 0.88 for the 272-day forward mean, 1.32 for the 120-day N_post;
  SD of N_fwd - 0.748 N_post = 1.33. P(PASS | step) / P(PASS | decay) at N_post 2 / 3 / 4 / 5 / 6 bp/day:
  0.65/0.35, 0.72/0.28, 0.78/0.22, 0.83/0.17, 0.87/0.13. **T2 separates the two models with about 80% accuracy only
  if N_post is near 5 bp/day; at 2-3 it is a weak discriminator.**

## Disclosure (known to the author before the freeze)
- SEGMENT (R883) published R508's committed 2x monthly net (P4): 7.25 (Dec), 14.25, 9.44, 7.43, 5.52, 5.16 (May),
  8.26 (Jun), 3.68, 4.60, 3.61 (Sep), and (P3) the mean daily |gap| 12.9 (Dec), 21.8 (Jun), 12.1 (Sep), and (P5) the
  top-20 |trailing 14-day gap| 45.3 (Dec), 49.3 (Mar), 36.7 (Apr), 30.2 (Jul), 20.1 (Sep), all coins 10.5 -> 6.4.
  So the before/after money split (T2 gate-0 labels) is roughly known (about 8.2 before, 5.0 after on R508's
  committed book) and the June peak of the daily |gap| is known; T1's fits, placebo ranks, S2, S3 and every forward
  cell were not.
- R920's slope-by-day numbers (0.71-0.86 before, 1.70-2.22 after on its 30 coins) are known: T3 is a replication.
- R510's forward looks (Dec 2026, its own design-gap book) and R566's Q4 reads of other venues are known to the lab,
  so the first months of T2's forward window are not blind for the lab, only for this lane's book.
- Seen before this file, none split at the event: the whole-window series statistics and the book's whole-window
  level in `power.json`.

## Multiplicity
- Trials in this lane: 19 = T1 2 decisive (S1, S2) + 2 labels (S3, S1b) + 4 NW-t robustness classes; T2 gate 0: 3
  after-minus-before cells, the book's break model, the rebuilt half-life, the monthly path (6); T2 forward 1
  decisive + 3 labels (7 bp, 21 bp, full hold); T3 1.
- Program trials before this lane: 9,787,464 (`registry.program_trials('registry/rounds.csv')`). Nothing here is a
  money pass; R923 changes the allocator's decay model at most.

## Forecasts (outside view, written after power and before the freeze)
- F916: T1 = STEP_FORMULA, p 0.07 (S1's MDE equals the whole fall; SEGMENT P5 shows a large March-April drop before
  the event; the formula change raises Kraken's pass-through of the premium, which pushes |D| up, not down).
- F917: S1 is STEP, p 0.12. F918: S2 is STEP, p 0.30 (arbitrage should shrink the premium; the thin-book mark noise
  floor does not move). F919: T2 PASS, p 0.35 (the 2x path fell after June in SEGMENT P4; R510's December look of
  about 4 bp/day is near the expected threshold).
- Resolutions: F917, F918 and F916 at the gate-0 run, F919 at the forward read. All four ids of the block are used
  by forecasts; the resolve outcomes go to the handoff for the orchestrator to number.

## What a result changes
- STEP_FORMULA: the allocator's CARRY_KHL input becomes the post-change level (a step), not a 6.1-month half-life;
  the forward T2 then checks it with money. NOT_STEP: the half-life model stands; SEGMENT's 6.1 months stays the
  input. STEP_MARKET: market-wide calm, not Kraken's rule. Whatever T1 says, T2 is the money check.

## Implementation
- `scripts/run_x_stepdecay.py run` verifies this file first, refuses a second read (`results/.read_started`),
  writes `results/summary.json`, `series_daily.csv`, `book_daily.csv`; `forward` writes `results/forward.json`.
- Known-answer tests `tests/test_x_stepdecay.py`: Newey-West by hand, the break model on a known step with and without
  the donut, the fall split, the STEP rule with NW and calibrated t, the placebo count and rank, the decay share by
  hand, T2's rule, the monthly half-life, the forward read end to end on a synthetic root (hand-computed nets at
  three costs, the threshold, PASS and FAIL, refusal before the read time and on a second read).
- Input sha256 at freeze:

| File | sha256 |
|---|---|
| `lab/stepdecay.py` | 76da15e520a007c7e21eb26a6b204e3d936b9f5d918cdc27c5bd792d9bdac285 |
| `scripts/run_x_stepdecay.py` | 80c1c33b0466cf73291a4d4c55889f4fee165ea63eb83e41b6b297722c1dd0b7 |
| `tests/test_x_stepdecay.py` | dcf399f23535e48e5685b503793640ee8bb49f54ccd83ed7ebae84aab525c7c5 |
| `scripts/run_x_shortsel.py` | 0a655185dd9883cf1b4c962c1ba3cb1865a503175f658301c75348a3d7eb11cd |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `experiments/xfund_eea_v1/symbols.csv` | cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0 |
| `experiments/x_stepdecay_v1/power.json` | 41b63b31f50380b2379ed373a3f59a5792d432e9ffb9149072a22346055fbcf3 |
| `docs/provenance/allvenue_funding.json` | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| `docs/provenance/index_gap_20261223.json` | 57f7c7c37b674687d17d7fc961c77402621268e68a293953a342c21849d28790 |
