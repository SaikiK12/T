# PREREG: x_dyn2_v1, a dynamic strategy against a well-executed fixed trend, and TID13 out of time

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R941
- **Owner (single writer):** Kiro, DYN2 track, unit DYN2LANE (branch kiro/dyn2-lane, worktree /projects/sandbox/wt-dyn2lane)
- **Date registered (UTC):** 2026-12-24
- **Owner request (2026-12-24, French; campaign/briefs/DYN2LANE.md):** a dynamic strategy better than R933's TID13,
  or the same one better executed; static strategies stop working, so the strategy must change with the market.
- **Track ids:** round R941; forecasts F1020-F1026 (resolve rows F1027-F1033; F1034 unused, returned); methods
  M1325-M1329.
- **Registry row:** R941 is appended in the freeze commit as RUNNING / PENDING: the backward read runs once after this
  freeze, and T-FWD stays open until the forward read in 2027.

## First-principles card (docs/reviews/back_to_basics_20261224.md section 5)
1. **Source:** trend and regime following on BTC/ETH: behavioural under-reaction and herding, plus crash risk paid by
   whoever sells into a trend. For TID13 the information is the style mix of the GMX cohort currently in expansion.
2. **Why large players leave it:** they do not; trend runs at large capacity and TID's data are public. By the lab's
   own rule this is a weak card.
3. **What kills it, and the first observable:** trend crowding and whipsaw regimes (TREND_ENS's trailing 13-week
   Sharpe turns negative); for TID13, GMX activity or the cohort's composition changing (weekly cohort accounts,
   R933's frame check counts them).
4. **Capacity:** not binding for a 2k-50k EUR account (BTC/ETH perps); about 20-60 one-side turnovers a year.
5. **Worst case:** a trend reversal or a crash gap. The 20% volatility target and the 1x-per-leg cap bound it; the
   labels report the max drawdown and the worst 4-week sum.
- The lane runs because it is the only out-of-time test of TID13 before 2027 and the first test of netted, sized and
  banded execution on the decoded library. FINDINGS reports whether the card's answers held.

## Question
On 2021-2023 data nobody used for these rules (window B):
- **T1:** does R933's trader-informed detector TID13, fed by the GMX v1 cohort, beat strategy momentum (SM13, R933's
  own accounting) and a plain 13-week trend (TREND13, netted)?
- **T2:** does execution (EXEC: netting, volatility target, no-trade band) raise the net Sharpe over NET for the trend
  ensemble and for TID13?
- **T3:** does a dynamic rule (DMA, TID13) beat the well-executed fixed trend ensemble (TREND_ENS EXEC)?
- **T-FWD (forward, 2027):** does the frozen pick beat cash and TSMOM_30d EXEC over 2026-10-01..2027-06-29?

## What the lab already knows (read for this file; not redone)
- R933 (`experiments/x_revdyn_v1/FINDINGS.md`): gate 0 on seen windows selected TID13 (pooled 2x Sharpe 1.00,
  +50.8%/yr); TID13 minus SM13 +51.0%/yr, NW t 2.35 (best of 2 against best of 2, seen windows). T-FWD pending.
- Dynamic choice has not paid here before: R233 regime switching NULL, R600 weekly best-pair NULL, R810 timing NULL0
  (`docs/methods/adaptive_policy.md`).
- DYN2BUILD (`campaign/handoffs/DYN2BUILD.md`, #191): engine and policies, 12 KATs; reproduces R933's experts to
  4.4e-16. DYN2V1 (`campaign/handoffs/DYN2V1.md`, #192): GMX v1 Arbitrum panel, 672 cohort accounts, weeks by exact
  boundary blocks.

## Data and code (sha256 pinned; every read refuses on a mismatch)
| file | sha256 |
|---|---|
| lab/dyn2.py | 0b3ec3dd503bebde222ee30d9b2cff5fe9eed4e73b0a471482d7f50ede3f852c |
| lab/dyn2pol.py | 90ca84a8aa6ad8343048fc2cb5d0803a188516f4ed9ff69e73ec9852e9c9460c |
| lab/dyn2lane.py | d1914ccf0daad1ed9c196e56e3281d25c04c7f90782fe97cadf8388da2272b7f |
| lab/revdyn.py | d8757a9d80e2313a2bf0f8491dd1cb49f70701b578f2eadae1b24c8b4b0c1e19 |
| lab/revtop_clone.py | 891e17162a3147ab6457e8c1d3a04be67d3ec43557c565f457eade6dcef7db0f |
| lab/rev3data.py | 50e92737c18a38828de5befd1026a0d333e1bf1c377b25e53b68f891936719af |
| scripts/run_x_dyn2.py | 86fe534500c0ba4e9a17bea87d4a0ee3aa9127eb1b7455a6c9d1b252412f4b49 |
| scripts/dyn2_build.py | a8e4fa02ceb7f3cc986fe66ff077a3dbc3c243c33879055fb42b07e4ddb32742 |
| scripts/rev3_fwd.py | 46d77812e86cc84742a76d858caede075d055b603019d02b9d72cdb1dd1b7ef4 |
| tests/test_dyn2.py | 6c354035d1be3f027fadadf26cb3ed19c215a77391a130f9f07854ac46bce550 |
| tests/test_dyn2lane.py | f813d4afc1543a80aea31fe5995c5004fed0f2dc13788f72764dc3d15400c446 |
| experiments/x_dyn2_v1/prefreeze.json | ea2d08a0a16b4f9894a01f4fd54c54331fdcc44bcf7ca9eac7de9f2760174af2 |
| experiments/x_revdyn_v1/power.json | 171ff3a51c452db209955cfa62344ba8cae5bb9eb8056c43dfeda777a771e0bc |
| docs/provenance/dyn2_experts_20261224.json | 8ae85f183cc3f95789f4d117beb72faf65fd5bdf041c5319b2f876db20d35ef2 |
| docs/provenance/gmxv1_20261224.json | b31f0c6ea36e77786fd0d966a6d47ab5188b4a32683d6f6fc005da2c59a26658 |
| docs/provenance/rev3_gmx_20261224.json | 4a3fa48cde1e18746094be342a37e29b5043eef48af1487aa3a7f06ee3241dba |
| data/dyn2_experts_20261224/experts/weekly_expert_returns_backward.parquet | 84f3bdedbe6acc326c515ba633d14b5ef90f07d72874dc246fb24080718d5e3c |
| data/dyn2_experts_20261224/grid/backward_weeks.parquet | 3395aa6a184804ad9b80a0abd073384d7121ba241941f8d57e76d5324390e579 |
| data/dyn2_experts_20261224/market/state_hourly_backward.parquet | 6030048f6aff181545304a0f2d4f5b6e71c74d62ea3291ab33938726ad905c8b |
| data/dyn2_experts_20261224/positions/backward_hourly.parquet | e1a6cb7411fd8b34f240c8d0a749ebc26f0feeea045adce83d30015fe5970602 |
| data/dyn2_experts_20261224/positions/r933_hourly.parquet | 8ef5f528cf4b8d5ee03dcaa7c46d65b684d4a9412445cbc71b71819f44164219 |
| data/gmxv1_20261224/cohorts/top1pct_membership.parquet | 8ff3159147cf3934d81342fe48da7b7f6f996de9fdcd1a8c27de654c54ee0c69 |
| data/gmxv1_20261224/panel/weekly_accounts.parquet | 8c382f6ec5dad9ff98c98654f56a4f6e575d858f6fac0ed9a3dde44e53406f5a |
| data/gmxv1_20261224/panel/weeks.parquet | 0f36e77863b13ab40350b8400ba63336e01d2a8093ec98d93d5b32469c4f4372 |
| data/rev3_gmx_20261224/cohorts/top1pct_membership.parquet | 184a538ee65821cc0d7b8120507f983b7e7bca1a2aa751d15a335e04cc3bf47f |
| data/rev3_gmx_20261224/experts/weekly_expert_returns.parquet | 22099c9d14c298d63bd672a8de82240c4653e0f109485248ae5a6b6e8c70043b |
| data/rev3_gmx_20261224/market/state_hourly.parquet | dc295f80ea7abe947801c4f0c456e63ca1d5811fb72f0c9cc90a72f0c166c16e |
| data/rev3_gmx_20261224/panel/weekly_accounts.parquet | 9bbc4f1149a4769a6d81947efa3d3652fe068aaecee51ebbdb7c2aae58c03149 |
- **Bounds at read time (pyarrow filters, never load-then-drop):** B rows with bar_open in [2021-02-02T00:00Z,
  2023-08-01T00:00Z) (BTC closes from 2021-02-01T23:00Z); no 2020 row (docs/GATES.md reserves Binance 2020). S rows
  with bar_open < 2026-09-30T00:00Z. Forward rows only through `scripts/rev3_fwd.py`'s bounded loaders, after the
  date guard. No row at or after 2026-10-01 before 2027-06-30T01:00Z.

## Windows
- **B, decisive:** the backward grid 2021-02-02..2023-07-31, 130 weeks of 7 days (option A, DYN2BUILD handoff; 2020
  reserved by docs/GATES.md).
  - B_all: weeks 13-129 (117 weeks, 2021-05-04..2023-07-31): every non-TID policy has a decision (13-week burn-in).
  - B_tid: weeks 43-129 (87 weeks, 2021-11-30..2023-07-31), fixed from the cohort's coverage counts
    (`prefreeze.json`): week 43 is the first decision week whose cohort at t-1 has at least 7 valid weeks among
    t-13..t-1 (R933's rule ceil(13/2)); no later week falls below 7. TID13, TID13_SCALED and every contrast with them
    use B_tid; the forward pick compares the 8 non-cash policies on B_tid (the common weeks).
- **S, labels:** R933's grid, weeks 26-164 (2024-01-30..2026-09-29). Contaminated: TID13 was selected there.
- **F, forward:** 2026-10-01..2027-06-29 (2026-10-01T00:00Z to 2027-06-30T00:00Z exclusive), 39 weeks (38 of 7 days
  and a last week of 6 days, `lab/revdyn.forward_weeks`), read once on or after 2027-06-30T01:00Z, after R933's
  forward fetch, whose files it reuses.

## Policies (`lab/dyn2pol.py` as built; weights from weeks < t only)
CASH, BETA_LONG, TSMOM_30d (static, one expert each); TREND_ENS (inverse-volatility mix of TSMOM_7d, TSMOM_30d,
BREAKOUT_20d over the trailing 13 weeks); TREND13 (sign of the book's trailing 13-week gross return: BETA_LONG or
BETA_SHORT); SM13, FS_Q, TID13 (R933's rules, `lab/revdyn.variant_weights`, unchanged); DMA (dynamic model averaging,
lambda 0.99, alpha 0.99, kappa 0.94, burn-in 13). SM13 and FS_Q use the experts' nets at the run's cost level.
- **TID13 on B:** `cohort_from_panel(DYN2V1 panel, DYN2V1 top1pct_membership, 130, week_map_by_from(v1 weeks, B))`.
- **TID13_SCALED (pre-registered sensitivity label):** the v1 cohort series multiplied by 0.319149 = the median
  |weekly cohort return| of v2 (R933's held cohort, 0.089833) over v1's (0.281477), computed in `prefreeze.json` from
  the two cohort series only, before any expert or policy statistic.
- **DMA's kappa:** 0.94 is kept. A primary copy of Koop and Korobilis (2012) could not be read here
  (personal.strath.ac.uk unreachable, the RCEA working-paper host failed TLS, no PDF reader in the environment), so
  their constant is not checked: disclosed, not changed.

## Execution modes and costs (`lab/dyn2.py` as built)
- **RAW:** R933's accounting (`lab/revdyn.meta_returns`): W[t] . G[t] minus c x 4.5 bp x |dW| (no netting).
- **NET:** positions netted per asset and hour; costs on net turnover; idle capital (1 - mean |X|) earns 1.13 bp a day.
- **EXEC:** NET plus the ex ante 20%/yr volatility target (RiskMetrics EWMA 0.94 of the 11 experts' daily gross
  returns, days < d), exposure capped at 1x per leg, then the no-trade band of half-width
  (3 lambda theta^2 (1 - theta)^2 / (2 gamma))^(1/3), lambda = the cost per side, gamma = 2.5.
- **Band constant, checked:** Gerhold, Guasoni, Muhle-Karbe and Schachermayer (2014, Finance and Stochastics 18;
  arXiv:1108.1167v4) eq. (2.9): pi_+- = pi* +- (3/(4 gamma) pi*^2 (1 - pi*)^2)^(1/3) eps^(1/3) + O(eps), with eps the
  relative bid-ask spread (bid = (1 - eps) x ask). A cost lambda per side around the mid gives
  eps = 2 lambda / (1 + lambda), about 2 lambda, so the half-width is (3 lambda pi*^2 (1 - pi*)^2 / (2 gamma))^(1/3):
  the engine's constant. `lab/dyn2.py` is not changed. Source: the ar5iv HTML of arXiv:1108.1167, fetched
  2026-12-24T15:04:13Z, sha256 of the extracted text ab0c7ead49901abb1e86c572f17bf08f53290313915593b19450b1b6e41efbb7.
  The engine has no fraction drift (summed returns), so the band only filters changes of the target.
- **Costs:** 4.5 bp per side x {1, 2, 3}; maker label 3.10 bp per side (0.68 x 1.5 + 0.32 x (4.5 + 2)), in all three
  modes (RAW with the linear cost form at c = 3.10 / 4.5). Timing: W[t] trades in the first bar of week t (R933).
- **NET minus RAW:** reported per policy and cost as two parts plus a residual: the netting saving (RAW's own and
  switching costs minus NET's cost) and the cash on unused capacity (NET's cash minus the CASH weight's cash); the
  residual (gross and funding, linear in the weights) must be about 0. It is accounting, not a hypothesis.

## Tests (decisive family, B at 2x; NW t with Bartlett lag 4)
- **T1, TID13 out of time (one hypothesis, intersection-union):** (a) TID13 minus SM13, both RAW, on B_tid; (b) TID13
  minus TREND13, both NET, on B_tid. Each: mean weekly difference > 0 with NW t >= 2. Its Holm p is the larger of
  the two one-sided p.
- **T2, execution (two hypotheses):** EXEC against NET net Sharpe, TREND_ENS on B_all, TID13 on B_tid: the Ledoit and
  Wolf (2008) delta-method HAC test of the Sharpe difference (section 3.1, Bartlett kernel lag 4; not their
  prewhitened kernel nor their bootstrap). Pass: difference > 0 and z >= 2.
- **T3, dynamic against static (two hypotheses):** DMA EXEC minus TREND_ENS EXEC on B_all; TID13 EXEC minus
  TREND_ENS EXEC on B_tid; mean weekly net differences at the same volatility target. Pass: mean > 0, NW t >= 2.
- **Holm (1979)** over the five hypotheses {T1, T2_TREND_ENS, T2_TID13, T3_DMA, T3_TID13} at a one-sided family-wise
  5% (p from the normal approximation). A hypothesis passes only when Holm rejects it and its own rule above holds.
- Answers: "the climber detector survives" = T1 PASS; "execution helps" = a T2 PASS; "a dynamic rule beats a
  well-executed fixed trend" = a T3 PASS.

## Labels (decide nothing)
- Every policy x mode x cost on B (B_all, and every policy on B_tid) and S (weeks 26-164): Sharpe (weekly x sqrt 52),
  %/yr, after-tax %/yr (x 0.686 on a positive year) minus the Livret A's 1.70%, max drawdown of the summed path, worst
  4-week sum, skewness, one-side turnover per year, BTC beta, the difference with BETA_LONG EXEC at the same cost (NW
  t) and the after-tax difference with it.
- The decisive contrasts at 1x, 3x and maker; T1 and T3 with TID13_SCALED; T2 for DMA and TSMOM_30d too.
- S: the reproduction check of R933's gate 0 (TID13 RAW 2x, weeks 26-164: Sharpe 0.997, +50.8%/yr) and TID13 minus
  SM13 RAW on S.

## Forward pick (frozen rule) and T-FWD (decisive, forward)
- **Pick:** the highest net Sharpe at 2x EXEC on B_tid among the 8 non-cash policies; a tie within 1e-9 goes to the
  simplest, in the order BETA_LONG, TSMOM_30d, TREND13, TREND_ENS, SM13, FS_Q, DMA, TID13. Written by the backward
  read to `results/backward.json` (`forward_pick`).
- **T-FWD:** over the 39 forward weeks at 2x, history carried from S (weights, EWMA, band state): the pick EXEC minus
  CASH and the pick EXEC minus TSMOM_30d EXEC. PASS iff both means > 0 with NW t >= 2 and Holm (two hypotheses,
  one-sided 5%) rejects both. REVERSAL (label) iff a t <= -2. Otherwise NULL. If the pick is TSMOM_30d, the second
  contrast is identically 0: CASH alone decides, and the verdict reads PASS_VS_CASH_ONLY or NULL_VS_CASH_ONLY.
- **Labels:** every policy forward at 2x in RAW/NET/EXEC; the pick at 1x and 3x EXEC; the pick against R933's frozen
  TID13 RAW forward series (`experiments/x_revdyn_v1/results/forward.json` `meta_forward_2x`, when it exists).
- **Read (one shot):** `.venv/bin/python scripts/rev3_fwd.py fetch` (R933's; repeatable, skips saved files), then
  `.venv/bin/python scripts/run_x_dyn2.py forward`, or both through `scripts/kiro_forward_reads.py run --lane R941`.
  It refuses before 2027-06-30T01:00Z (`lab/dyn2lane.READ_FROM_S`) and refuses a second read (marker
  `results/.fwd_read_started`, created atomically after the preflight: every fetched file present, the held files
  against this table, the 2026-09 check month equal to the held state). It writes `results/forward.json`.
- **Reserved series** (rows in `research/discovery/radar/denylist.csv` in this freeze commit): Binance BTCUSDT and
  ETHUSDT price and funding, and GMX (all accounts), 2026-10-01..2027-06-30.

## Power (dispersion only; `prefreeze.json` from R933's `power.json`, no outcome of B)
- R933's sd of weekly differences at 2x (weeks 0-112): pairwise expert median 9.0%, expert minus cash 7.0%.
- MDE80 (one-sided 2.5%, R933's formula) of the annual Sharpe of a difference: 1.79 at 130 weeks, 1.88 at 117
  (B_all), 2.19 at 87 (B_tid), 3.32 at 39 (F). In money at the pairwise sd: 116, 122, 142 and 215%/yr.
- So T1 and T3 can only see very large edges; a NULL is weak evidence and is reported so. T2 compares two books of the
  same weights, highly correlated, so its noise is smaller than these figures (not quantified before the read).

## Multiplicity and trials
- Decisive families: {T1, T2 x 2, T3 x 2} on B (Holm, five hypotheses); T-FWD on F (Holm, two).
- **Trials for the R941 row:** 9 policies x 3 modes x 4 costs on B (108), TID13_SCALED (12), S (108), F (2x: 27;
  pick at 1x and 3x: 2) = 257. Benchmarks are counted in.
- Program trials so far: 9,789,401 (`registry.program_trials('registry/rounds.csv')`, 2026-12-24).

## Forecasts (outside view, written before the freeze; `registry/forecasts.csv` in the freeze commit)
- Family pass share (`scripts/base_rates.py --family portfolio --power 0.2`): 0.10 (8 decided). The lab's dynamic
  lanes R233, R600 and R810 are NULL; R933's TID edge rests on seen windows (best of 2 against best of 2).
- F1020 R941-T1: T1 PASS. p = 0.07.
- F1021 R941-T2-TREND_ENS: T2 PASS for TREND_ENS. p = 0.12.
- F1022 R941-T2-TID13: T2 PASS for TID13. p = 0.08.
- F1023 R941-T3-ANY: T3 PASS for DMA or TID13. p = 0.06.
- F1024 R941-TFWD: T-FWD PASS (including PASS_VS_CASH_ONLY). p = 0.04.
- F1025 R941-PICK-DYN: the forward pick is a dynamic policy (TREND13, SM13, FS_Q, DMA or TID13). p = 0.45.
- F1026 R941-T1a-SIGN: TID13 minus SM13 RAW at 2x on B_tid has a positive mean (sign only). p = 0.55.

## Evidence lineage and admission
- Methods: M1325 (netted execution and the NET - RAW split), M1326 (EXEC: volatility target and no-trade band),
  M1327 (DMA over the expert library), M1328 (TID13 out of time on GMX v1 with the scale label), M1329 (trend
  baselines TREND_ENS/TREND13 and the frozen forward pick). Parents: R933 (M1344-M1347), DYN2BUILD (#191), DYN2V1
  (#192).
- `docs/GATES.md`: a frozen forward window with a dated one-shot read, costs at 1x/2x/3x, a power calculation (low),
  a dependent-null estimator (NW, HAC). Not met: leave-two-coins-out (two coins only). Not a money gate; no order,
  key or money.

## Stop rules
- One backward read (`scripts/run_x_dyn2.py backward`, marker `results/.read_started`) and one forward read. No new
  policy, mode, cost, window, lag, test or pick rule after this freeze; anything else is post hoc and labelled. If
  the forward data cannot be fetched, the lane reports DATA_GAP (never PASS). A NULL is recorded with the same care
  as a PASS.
