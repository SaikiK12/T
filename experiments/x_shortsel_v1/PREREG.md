# PREREG: x_shortsel_v1, does R275's carry book earn more on coins whose only EU-regulated short is Kraken's perp (H-SCARCE)?

Freeze with `lab.prereg.freeze()` before any statistic that links D, |D| or a book's P&L to `only_k`. After that this
file is never edited.

- **Registry id:** R877
- **Owner (single writer):** Kiro unit SHORTSEL, branch `kiro/w12-shortsel`
- **Date registered (UTC):** 2026-12-23

Method rows: M1260 (MENDELEEV2's candidate K25, the selector; this lane tests it), M1275 (new: the frozen forward read
T2/T2b of the selector after R569's Kraken reserve), M1276 (new: the thinness controls of a venue-scarcity selector,
a volume-matched book and a cost-asymmetry cell). Tests T1-T4 are labels inside the one registry row R877.

## Question
CARRY_KHL (R508's R275 book on Kraken PF_ perps against Hyperliquid perps) earns the level gap D = Kraken minus
Hyperliquid funding in both directions. H-SCARCE: where Kraken's perp is the only EU-regulated leveraged venue for a
coin (`only_k`), Kraken's EEA flow has nowhere else to go, so |D| is larger and more persistent and R275's rule earns
more per capital-day there. Two claims are kept apart: the **selector** (money: does the `only_k` book earn more?) and
the **mechanism** (scarcity beyond thinness: does `only_k` predict |D| once volume is controlled?).

## Units and sign
- D = Kraken minus Hyperliquid funding paid by longs, bp/day of notional (R895's definition and code:
  `scripts/run_x_shortcon.py` `daily_funding` + `gap_daily`; days with >= 20 hourly rows, coin-months with >= 15 days;
  daily D winsorized at R895's pooled 1st/99th percentiles, -87.76 and +159.20 bp/day).
- Book net = R275's: (gross - cost x legs) / (2 x K) per day, bp/day of book capital (2 legs x K slots of equal
  notional); gross = price change of the long leg minus the short leg plus funding received minus paid
  (`lab.xfund`, unchanged). Costs 7 / 14 / 21 bp per leg per side (1x / 2x / 3x). The decided cost is 14 bp (2x).

## Treatment (static facts, fixed; R895's `experiments/x_shortcon_v1/treatment.csv`)
- `only_k` = 1 when a coin has no EU-reachable regulated short other than Kraken's perp (no Kraken spot margin short,
  no OKX Europe X-Perp, no One Trading perp, no CME future), by month 2026-01..09 (R895 PREREG for the columns).
- Universe = R508's table `experiments/xfund_eea_v1/symbols.csv` (111 coins) restricted to the 106 coins with a
  treatment row (ACE, PEOPLE, PIXEL, PNUT, USUAL have none).
- **T1 (seen) universes, fixed at the January 2026 status** (the last status before the book's first day; December
  2025 uses January's status: the same static facts give the same values): `only_k` 25 coins, `not_only_k` 81, all 106.
- **T2 (forward) universe, fixed at the September 2026 status** (the last seen month): `only_k` 11 coins (BOME,
  BRETT, CAKE, CATI, CFX, CHILLGUY, MELANIA, NEIRO, RSR, SUPER, W; September's other two, MNT and PONS, are not in
  R508's table), all 106. No update after the freeze; a coin without forward data is simply never eligible.
- Known caveat (R895 `check_second_source.json`): CAKE, MELANIA, MNT and W are on Kraken's margin page but have no
  `leverage_sell` in the API; T2 reports a label without CAKE, MELANIA and W (8 coins, K 1).

## K (slots) scales with the universe
K(n) = max(1, floor(20 n / 111 + 0.5)): R275's slot density on R508's table (20 slots per 111 coins). all 106 -> 19,
`only_k` 25 -> 5, `not_only_k` 81 -> 15, forward `only_k` 11 -> 2. Why: K20 on 25 coins holds nearly every coin above
the threshold, so it does not select; th5% alone (K = n) leaves most slots empty and dilutes the capital; the same
density keeps each book holding the same share of its universe, so nets per capital-day compare like with like.

## Data (rows < 2026-10-01 filtered at read time, pyarrow filters)
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet`, venues kraken and hyperliquid (main dex), guard pass,
  hour in [2025-11-01, 2026-10-01); Kraken starts 2025-12-17 09:00 (no earlier Kraken funding is held: HEDGEMAP's BLOCK
  14:22Z and every file of `data/allvenue_funding/kraken/funding`). All settlements are hourly (interval_h 1).
- Prices and volumes: `data/allvenue_funding/{kraken,hyperliquid}/bars/<symbol>.parquet` daily bars (t = bar open,
  base-unit volume; USD volume = volume x close), t in [2025-10-27, 2026-10-01).
- Day axis from 2025-11-01; first book day 2025-12-31 (the first day with 14 days of funding), last interval
  2026-09-29 -> 2026-09-30: 273 book days.
- Checks done before the freeze (`power.json`, no only_k link): the pool's bars equal KRAKENIMPACT's separate fetch of
  the venues' own 1d candles on every coin-day 2026-01..09 (Kraken 106 coins / 28,690 coin-days, HL 105 / 28,341:
  close and volume identical); R862's `vol_usd` is the same bars (corr 1.0), so it is not a second source. R508's own
  table (111 coins, K20) rebuilt here earns 6.15 bp/day at 1x on the 273 days against R508's committed 7.19 (its
  kraken_hist data and its start on 2025-12-08: path dependence), daily correlation 0.88.

## Tests and frozen decision rules
- **T1, money at gate 0 (seen, reported, decides nothing alone).** R275's rule `L14d th5%` with K(n) on all, `only_k`,
  `not_only_k`; one replay each from the common first day; net at 7/14/21 bp; rows: whole window (2025-12-31..
  2026-09-29), 2026 only, 2026-07..09. Differences day by day: `only_k` minus all and `only_k` minus `not_only_k`.
  Inference: mean and week-clustered CR1 t (ISO weeks).
  - **PASS0** if `only_k` minus all at 14 bp, whole window, > 0 with t >= 2 and the `only_k` book's net > 0; FAIL0
    otherwise.
  - M1260's own falsifier (MENDELEEV2): falsified if the T3a |D| gap has t < 2 or the `only_k` book does not beat
    `not_only_k` at 14 bp (whole window).
  - Labels (M1276, reported): `only_k` minus a **volume-matched** book (each `only_k` coin's nearest `not_only_k` coin
    by log Kraken USD volume of 2025-12-01..30, greedy from the thinnest, without replacement; 25 coins, K 5) at 14 bp
    by window; **cost asymmetry**: `only_k` at 21 bp minus all at 14 bp by window (thin Kraken books cost more:
    R510 measured 18 bp per Kraken leg-side); the forward universe (11 coins, K 2) on seen data, whole window, 3 costs
    (look-ahead: its membership is September's); net per deployed capital-day at 14 bp for the three books;
    `only_k` minus all at 14 bp by quarter (2026Q1, Q2, Q3).
- **T2, decisive (forward; read on or after 2027-06-30T01:00Z).** `only_k` (September status, 11 coins, K 2) minus
  all (106, K 19), both with R275's rule unchanged, decisions 2026-10-01..2027-06-29 (272 days), last close
  2027-06-30 00:00, 14 bp per leg. Lookback and guard history from the pool's seen rows (2026-08-15..09-30) spliced to
  the forward root's rows >= 2026-10-01. `scripts/run_x_shortsel.py forward --root <root>` verifies this file,
  refuses before the read time and runs once (`results/.forward_read_started`).
  - **PASS** if the difference > 0 with week-clustered t >= 2 and the `only_k` book's net at 14 bp > 0; **FAIL**
    otherwise. Reported: 7 and 21 bp, `only_k` at 21 minus all at 14, the label without CAKE/MELANIA/MNT/W.
  - **T2b (label, the out-of-time mechanism test):** coin-month |mean D| on the frozen `only_k` dummy, month FE,
    coin-clustered CR1, 2026-10..2027-06 (R895's clip bounds). SUPPORTED if b > 0 with t >= 2, NULL otherwise.
  - Forward data: R509's root (`data/xfund_eea_fwd/{kraken,hyperliquid}/{prices,funding}/<symbol>.parquet`, daily
    bars and hourly settlements for all 111 coins from 2026-10-01, kept in the GitHub Actions cache by
    `.github/workflows/claude-carry-paper.yml`), or a rebuild of the same layout from the public APIs before
    2027-09-30 (Kraken's funding history serves one year). No new recorder.
- **T3, labels (seen).** Coin-month panel 2026-01..09 (month's `only_k`), month FE, coin clusters (R895's `pooled`).
  - T3a: |mean D| ~ `only_k` (**selector form**) and ~ `only_k` + log Kraken USD volume + log HL USD volume of the
    month (**mechanism form: scarcity beyond thinness**). SUPPORTED if b > 0 with t >= 2, NULL otherwise. Robustness:
    mean daily |D|, both forms.
  - T3b, incremental value: the month's gross carry in the rule's direction, sign(trailing 14-day mean D) x mean D
    (>= 10 trailing days), on |trailing 14-day mean D| (the rule's own signal) + `only_k`. SUPPORTED if the `only_k`
    coefficient > 0 with t >= 2. Robustness: raw D.
  - T3c, decay: the monthly |mean D| gap (`only_k` minus others), and a half-life from A exp(-lambda m) fitted by
    least squares on the 9 monthly gaps; "fitted" if lambda > 0 with lambda / SE >= 2.
- **T4, out-of-time label (design fixed here, not run by this unit).** Kraken hourly funding reconstructed as
  a + b x (mark / index - 1) from Kraken charts v1 1h mark and spot (index) candles, a and b fitted by pooled OLS on
  2025-12-17..2026-09-30 (INDEXGAP's `data/index_gap_20261223`); used only if the fit's coin-day R2 >= 0.8. Window
  2025-06-01..2025-12-16, requests bounded before 2025-12-17. `only_k` rebuilt by R895's rules from listing dates:
  Kraken margin from the Wayback 2025-02-14 and 2025-11-13 snapshots, no X-Perp and no One Trading before 2026, CME
  BTC, ETH, SOL (2025-03-17), XRP (2025-05-19). Test: T3a's two forms on those coin-months; SUPPORTED if b > 0 with
  t >= 2. Reported with the calibration fit. 2 trials when run.
- **Lane verdict (R877 row):** RUNNING / PENDING until T2 is read; the gate-0 numbers go in the row's note (as R508,
  R443). At the read: PASS if T2 PASS; NULL otherwise (T2b named in the notes).

## Power (run before this file: `scripts/run_x_shortsel.py power` -> `power.json`; no only_k link)
- Money: placebo books on 80 random coin sets of the frozen sizes (difference to the all book at 14 bp, seen 273 days):

| set | K | median week-clustered SE | MDE80 bp/day | power at 2 bp/day |
|---|---|---|---|---|
| 25 coins, uniform | 5 | 1.27 | 3.56 | 0.35 |
| 25 coins, thinnest half by volume | 5 | 1.47 | 4.12 | 0.27 |
| 11 coins, uniform | 2 | 1.65 | 4.62 | 0.23 |
| 11 coins, thinnest half | 2 | 2.13 | 5.98 | 0.15 |

  The all book itself earns 5.94 bp/day at 14 bp (t 6.24) on the seen window. **T2 decides only a strong selector
  (about 6 bp/day, an `only_k` book earning twice the all book); at 2 bp/day it is a monitor (power 0.15-0.23).** T1
  at 2 bp/day has power 0.27-0.35.
- T3a: MDE80 of the coin-level `only_k` gap in |mean D| = 5.32 bp/day without controls, 4.59 with the volume controls
  (105 coins, 961 coin-months; corr(only_k, log Kraken volume) -0.50 across coins), against MENDELEEV2's expected
  6 (power about 0.88 / 0.95). T2b has about the same design over 9 forward months.

## Disclosure (what the author knew before the freeze)
- R895's FINDINGS (P4): in January 2026 the 25 `only_k` coins had a cross-coin SD of D of 28.0 bp/day against 6.9; by
  September 10.7 against 6.9; Kraken's premium in 41% of `only_k` months against 18%. So the seen |D| gap (T3a, T3c)
  is known to be positive in direction: T3a's selector form is **circular** and decides nothing; the mechanism form,
  T1's money cells and every forward cell were not known.
- R895 named the largest mean-D coins (NEIRO, PONS, ZK, BRETT, CHILLGUY): four of the five are `only_k`.
- Seen before the freeze (no only_k link): the all book's level and the placebo sets above; R508's committed level.

## Multiplicity
- Trials in this lane: 74 = T1 27 levels + 18 differences + 15 labels (matched 3, cost asymmetry 3, forward universe 3,
  per-position 3, quarters 3) + T2 1 decisive + 4 reported (7 and 21 bp, cost asymmetry, without the caveat coins)
  + T2b 1 + T3 8 (T3a 2, robustness 2, T3b 2, decay 2). T4 adds 2 when run.
- Program trials before this lane: 9,787,168 (`registry.program_trials()`). Nothing here is a money pass.

## Forecasts (outside view, written after power and before the freeze)
- Prior that `only_k` carries a selector worth 2 bp/day forward: 0.25 (R895 found the cross-coin spread compressing
  inside `only_k`; THINMM and INDEXGAP read thin Kraken books as pushed by local flow, which a volume control absorbs).
- F380: T2 PASS, p 0.10. F381: T1 PASS0, p 0.35. F382: T3a mechanism form SUPPORTED, p 0.30. F385: T2b SUPPORTED,
  p 0.30. Resolutions: F383 (F381) and F384 (F382) at the gate-0 run; F380 and F385 at the read (ids then).

## What a result changes
- T2 PASS: a coin selector for CARRY_KHL (hold `only_k` coins first), worth a forward paper book with measured thin-book
  costs. FAIL: keep R275's trailing 14-day mean on all coins; the selector is not worth Kraken's thin-book costs.
- T3a mechanism NULL with the selector form SUPPORTED: the |D| gap is thinness, not regulated-short scarcity.

## Implementation
- `scripts/run_x_shortsel.py run` verifies this file's sha256 first, refuses a second read (`results/.read_started`),
  writes `results/summary.json`, `daily.csv`, `coin_month.csv`. `forward` writes `results/forward.json`.
- Known-answer tests: `tests/test_x_shortsel.py` (slots, week-clustered t by hand, net units and sign, the match, T2's
  rule, the forward read end to end on a synthetic root with hand-computed nets and T2b slope).
- Input sha256 at freeze: `scripts/run_x_shortsel.py` 0a655185dd9883cf1b4c962c1ba3cb1865a503175f658301c75348a3d7eb11cd,
  `tests/test_x_shortsel.py` 33b00f7c7da5807c0cf922e1e25cbea36e26e9bde2ce51292fbe56d90f8d5567,
  `scripts/run_x_shortcon.py` e5eaba8ff08559ff6355ae1f285d2f4719c57c14b93888c127f7ce2f1617092d,
  `scripts/kraken_who_pays.py` 81b5698ab6b1c7e1dce4b49ead1c1a50507782b9e8e583e932c7fb11592a6608,
  `lab/xfund.py` d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d,
  `lab/prereg.py` 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508,
  `experiments/x_shortcon_v1/treatment.csv` 51216f4aa294e8b18991b3494a80208247a3013a7a640a3fd0c16160ddce89b1,
  `experiments/xfund_eea_v1/symbols.csv` cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0,
  `experiments/x_shortsel_v1/power.json` a811cda114c699e2f3d3a689efd1d837e9ca8c3f57e61f7cdeaceaaef86b97a8,
  `docs/provenance/allvenue_funding.json` 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb,
  `docs/provenance/kraken_impact_20261223.json` a8d973b9da0f5446f9bc4e8add6be0ab932c35604681a2773e212e566e8958f5.
