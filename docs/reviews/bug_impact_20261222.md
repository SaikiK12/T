# Do the wave-2 bugs flip past verdicts? (REAUDIT, 2026-12-22)

**No verdict flips.** Four rounds keep their verdict with a lower statistic (WEAKER), one holds unchanged, and the
others either never used the buggy code in their decisive statistic or cannot be recomputed from committed files.
No line was added to `docs/reviews/room_20261125/label_caveats.md`, because it takes one line per FLIPS and there are
none.

- **Code:** [`scripts/bug_impact.py`](../../scripts/bug_impact.py), with known-answer tests in
  [`tests/test_bug_impact.py`](../../tests/test_bug_impact.py). Run `python scripts/bug_impact.py`; it takes about
  2 s.
- **Outputs:** [`bug_impact_20261222/`](bug_impact_20261222/). `table.csv` holds the computed rows. Each recomputation
  has its own CSV, and `r_ratios.csv` lists the variance ratios.
- **What it reads:** only committed `experiments/*/results` files. It reads nothing from the data pool, no reserved
  sample and no forward window. No round was rerun, so ids R900–R909 are unused.
- **Parity:** before applying a fix, every recomputation first reproduces the lane's own number with the frozen
  code. R411's t (5.50 / 4.40 / 2.59 / 1.27) matches exactly. R276 and R282's rank-IC t matches within 1e-4, with
  every `rc_pass` the same. R185's replication flags match every row. A test checks each of these.

## The bugs and how each was measured

| # | Bug (file) | Fix | How the impact is measured |
|---|---|---|---|
| 1 | `lab/stats.newey_west_t` with Bartlett lag = horizon h on overlapping h-period sums (the FOUNDATION rule). The engine's factor mode does the same: `engine/src/factors.rs:13,337` sets lags = ceil(h / step). | `lab/stats_v2.newey_west_t_overlap` (Hansen-Hodrick, uniform weights to lag h-1) | Recompute on the committed series. Where only per-cell t values are committed, use the iid bound t·√r(h). |
| 2 | DTB3 is a discount rate, and some runners accrue DTB3/100/365 (`lab/tbill.py` lists them) | `lab/tbill.coupon_equivalent` | Map the runners to rounds. The shift is +0.098 %/yr at 4.02% and +0.109 at 4.34%. |
| 3 | The `lab/screen.py` validation window ended on the first holdout close | Fixed in place (875e03c9a) | Rounds whose books reached validation |
| 4 | `lab/policy.persistence_ic`: ties from strategies that never fired | Fixed in place (875e03c9a) | Rounds where the IC entered the verdict |
| 5 | `lab/levcarry.py:114,124` charge maintenance on the pre-move notional (m - mm) | `lab/liquidation.iso_liq_move`: (m-mm)/(1-mm) for a long, (m-mm)/(1+mm) for a short | Recompute from R280's committed liquidated legs |

**The size of bug 1.** r(h) is the ratio of the expected Bartlett long-run variance to the true one, for iid returns
and large n. The t inflation is 1/√r.

| Design | h | Lag | r | t inflation |
|---|---|---|---|---|
| Overlapping h-day sums, lag = h (FOUNDATION) | 3 / 7 / 10 / 30 | h | 7/9, 35/49, 0.700, 0.678 | 1.13, 1.18, 1.20, 1.21 (1.22 as h → ∞) |
| Atlas: day mean of hourly-start h-hour sums, lag ceil(h/24)+2 | 1 / 4 / 12 / 24 / 72 h | 3 / 3 / 3 / 3 / 5 | 1.000, 0.987, 0.959, 0.917, 0.833 | 1.00, 1.01, 1.02, 1.04, 1.10 |
| mlrank IC, lag max(5, 2·hold) | 7 | 14 | 0.848 | 1.09 |

The atlas's +2 lags absorb most of the overlap. The damage is concentrated where the lag equals the horizon in
days: R411, and the 72 h and 168 h factor series.

## 1. FLIPS

None. No round fails its frozen gate under the fix (FLIPS), and none fails under the iid bound alone (FLIPS_BOUND).

## 2. Rounds the bugs touched, recomputed

| Round | Bug | Old statistic | New statistic | Gate | Class |
|---|---|---|---|---|---|
| R411 dvolvrp_v1 (DATA_PASS) | 1 (NW lag 30 on 30-day windows, `scripts/run_dvolvrp.py:28,59`) | NW t: BTC gap 5.50, BTC varswap 4.40, ETH gap 2.59, ETH varswap 1.27 | **4.56, 3.68, 2.13, 1.05** (iid bound 4.52, 3.62, 2.13, 1.05) | Gate 0 measurement; FINDINGS reads the premium as real (t ≥ 2) | **WEAKER**: the gap stays above 2 for both coins; ETH's variance swap was not significant before either |
| R276 xvfac_v1 (PARTIAL) | 1 (engine factor IC t, lags 1/3/7 at 24/72/168 h) | 2 of 18 series pass the reality check (bn_fund_3d at 72 h and 168 h); PARTIAL | 1 of 18: **bn_fund_3d 72 h drops to \|t\| 4.9425 against the p95 of 4.9427**; 168 h still passes at 5.15 (was 6.14); PARTIAL | \|t\| > bootstrap p95, and the 24 h book > 0 at 1x and 2x (`scripts/qx_run.py:166`) | **WEAKER** (the 72 h series is at the threshold) |
| R282 pitfac_v1 (PARTIAL) | 1 (same) | 18 of 27 pass; age and vol_mcap pass; age t 13.8 / 11.4 / 10.2 at 24 / 72 / 168 h | 18 of 27 pass, the same factors; age **13.7 / 10.1 / 8.7**. The smallest margin is size 168 h at 5.80 against 5.49 | same, with p95 5.49 | **WEAKER** |
| R185 atlas_v1 (CONFIRMED) | 1 (atlas lag ceil(h/24)+2) | CGE replication against placebo: main+clock 47.6% vs 9.1%, flow 35.6% vs 0% | **Bound per cell:** 47.3% vs 8.8% and 29.8% vs 0%. Conditional cells: 51.3% → 50.8% and 33.7% → 33.7% | R185's PREREG has no numeric rule. Read against R195's frozen SIGNAL rule (≥ 20 replicated, ≥ 25%, ≥ 2× placebo) | **WEAKER** (bound) |
| R280 levcarry_v1 (DATA_PASS) | 5 | iso_daily at L = 1: 155 liquidated legs, all short (`results/audit_l1.csv`) | ≥ 155: a short's documented threshold is lower (0.905 < 0.950 at mm 5%; 0.980 < 0.990 at mm 1%), so every one stays liquidated | Safe L ≥ 3 needed; the pre-committed action is to stay at 1x | **HOLDS**. The action is already at its floor, and every book keeps legs liquidated at 1x |

Notes on the recomputations:
- **R411.** Hansen-Hodrick covers the 29-day overlap only. DVOL is itself persistent beyond 30 days, which neither
  estimator covers, so 4.56 and 2.13 are still upper estimates.
- **R276 and R282.** The engine's bootstrap null (`factors.rs:235-268`) takes an iid t on block-resampled series and
  calls no Newey-West function. The fix therefore leaves the committed p95 unchanged, and each recomputed |t| is read
  against it.
  - A pass needs p_RC < 0.05, which only the 2,000 null draws decide exactly.
  - R276's 72 h series (0.0002 below p95) is therefore undecided. The verdict does not depend on it.
- **R185.** The bound assumes every hour of a day contributes and that returns are iid. A cell active on fewer hours
  overlaps less, so the bound is conservative.
- **R280.** Long legs would get a higher threshold under the documented formula. None of the 155 legs is long.

## 3. Rounds confirmed unaffected

The buggy code is not in their decisive statistic. "Daily net" means a book's own daily P&L, one non-overlapping
value per day. Lag 5 or 10 on such a series is the correct use.

| Round | Bug checked | Why it is unaffected (evidence) |
|---|---|---|
| R190 carry_v1, R191 carry_holdout, R197 flow72_v2 (CONFIRMED) | 1 | The t comes from `lab/events.summary` with lag 10 on the daily book net (`lab/events.py:92`; `scripts/run_carry.py:56`, `run_carry_holdout.py:45`, `run_flow72_slices.py:51-70`) |
| R216 venue_gap_v1, R262 impact_v1, R264 accounting_v1 (DATA_PASS) | 1 | Lag 10 on daily nets (`run_venue_gap.py:35`, `run_impact.py:113`, `run_accounting.py:118-120`, `run_regime.py:77-171`) |
| R288 xfund_lt_v1, R391 reserved_batch2 (CONFIRMED); R275 xfund_v1, R277 xfund_kd_v1, R392 reserved_batch3 (PARTIAL) | 1 | qx spread mode, `nw_lags = 10` on daily nets (each lane's `spec.toml`; `engine/src/spread.rs:418`). Only factor mode (R276, R282) sets lags from the horizon |
| R437, R438 carry_v2_audit, R439 carry5 (CONFIRMED) | 1, 2 | Lag 10 on daily deltas (`run_carry_v2_audit.py:83`, `run_carry5.py:101`). The 4.13% T-bill is "reported, not a gate" (`run_carry_v2_audit.py:47`) |
| R483 carryhurdle_v1 (CONFIRMED) | 1, 2 | Lag 10 on daily books (`run_carryhurdle.py:65`). The 4.13% bill is "report only" (`run_carryhurdle.py:9`) |
| R800 e_tsmom_long (CONFIRMED) | 1 | Lag 10 (not 5) on the daily net and its alpha (`run_e_tsmom_long.py:33,70`) |
| R509, R510, R527 forward carry books | 1 | R510 uses lag 5 on the daily fund_book (`read_xfund_eea_fast.py:30,58`). R527 uses `read_combined_gap3_fast` NW_LAG on daily nets (`read_gap3_fast_30d.py:24,36`). R509 uses lag 10 on the daily net (`read_xfund_eea_fwd.py:76`) |
| R335 locked_carry_v1, R536 locked_carry_alts_v1 (DATA_PASS), R412 boroslock_v1 (DATA_PASS) | 2 | Their T-bill is FRED **DGS3MO**, a constant-maturity yield already on an investment basis, not DTB3 (`locked_carry_v1/PREREG.md:67`, `locked_carry_alts_v1/PREREG.md:37`, `boroslock_v1/PREREG.md:44`). R412's four checks concern only settlement fidelity (`PREREG.md:68-74`) |
| R600, R601, R602, R430 (the DTB3 runners) | 2 | All NULL or LEVER_NONE. The fix only raises the hurdle, so none can turn into a pass. BUGMONEY already showed that bug 5 cannot flip R602 |
| R234, R238, R245 (screen) | 3 | No book reached validation; every book stopped at discovery (`results/verdict.json`) |
| R236 amihud_v1 (screen, NULL) | 3 | Validation −9.2 bp/day. Dropping the one leaked day could turn the mean positive only if that day lost 546 × 9.2 bp ≈ 50% |
| R263 brute5k_v1 (NULL) | 4 | The persistence IC (mean 0.044, t 1.30) is descriptive (`brute5k_v1/FINDINGS.md:58`). The verdict rests on the walk-forward NW t 0.96 |
| R299 mlrank_v1, R304 mlrank_v2 (PARTIAL) | 1 | The decisive book t runs on a non-overlapping grid (`run_lotcap.py:209-218`). Only the descriptive IC t uses lag 2·hold (inflation 1.09). Both labels are already superseded (`label_caveats.md:11-12`) |
| R183 hypermine_expand, R403, R407, R497 (DATA_PASS) | 1, 2 | Coverage, mechanics or data qualification. No Newey-West t on overlapping sums and no DTB3 hurdle |
| R750 d_macro_release_v1, R755 d_weekday_vol_v1 (PARTIAL) | 1 | Their runners do not call `newey_west_t` (`run_d_macro_release.py`, `run_d_weekday_vol.py`) |
| NULL rounds with overlapping-horizon NW: R186, R187, R193, R201, R295, R303, R307, R308, R409, R410 | 1 | The fix raises the variance estimate (shown on R411, R276 and R282), so a NULL stays NULL. Not recomputed one by one |

## 4. Not recomputable, and not checked

| Round | Bug | Class and reason |
|---|---|---|
| R181 unlocks_deep (CONFIRMED) | 1? | **NOT_RECOMPUTABLE.** An old-session round with no code or data in this repo (`docs/archive/OLD_SESSION_EDGES.md:35`). It is an event-level t (n 138, t 4.06) with an unknown estimator, so no bound applies |
| R192 atlas_ctx, R195 atlas_mtf (CONFIRMED) | 1 | **NOT_RECOMPUTABLE.** `results/report.json` keeps family counts only, not per-cell validation t. A flip needs the replication rate to fall below max(25%, 2× baseline). R195 would have to go from 54.3% to under 25%; R192's SIGNAL families from 49.8 / 67.7 / 70.7% to under 25%. That means more than half of the replicated cells sitting at \|t\| ∈ [2, 2.19), where 2.19 is the largest atlas inflation (72 h). For comparison, R185's per-cell bound moved its rates by 0 to 5.8 points |
| R240 posimpulse_v2 (NULL) | 3 | **NOT_RECOMPUTABLE.** Only book summaries are committed. Validation imp72/H is +6.6 bp/day, t 1.33, against a gate of 1.5. Dropping the leaked day could reach 1.5 only if that day lost about 4.6% (about −4 long-run sd). This direction would turn a NULL into a pass, not the reverse |
| R280 cross-margin claims | 5 | **NOT_RECOMPUTABLE.** "1x never liquidates on cross" and "R278 B and R279 B survive 2x" need the day-by-day account simulation. `events.csv` is not committed. A one-leg venue account behaves like iso, where a short now liquidates at a 0.905 move instead of 0.95. The 1x action does not depend on these claims |
| R406 lockcarry_fwd2, R413 boroslock_fwd (RUNNING, forward) | 2 | **Not read** (forward windows). Their MECHANICS PASS includes "mean excess over the T-bill paid ≥ 0" from the DTB3/100/365 accrual (`lab/tbill.py`), about 0.1 %/yr too generous. Read them against `tbill.daily_from_discount` as well when they come due |
| R286 reserved_batch1, R429, R538 and the other PENDING rounds | – | Not read (not decided yet) |
| The other CONFIRMED, DATA_PASS and PARTIAL rows | 1 | Not checked one by one. A script intersected each lane's PREREG-referenced code with the overlapping-NW call sites (every `newey_west_t`, `nw_skip`, `era_nw` and engine factor call with a horizon lag). Only the rounds in sections 2 and 3 matched. R143, R144, R181 and R183 have no PREREG in this repo |

**An observation, not one of the five bugs.** `scripts/run_locked_carry.py:135` accrues DGS3MO as
log1p(r)/8760 an hour, which earns exactly r a year. A holder rolling 91-day bills at r earns
(1 + r·91/365)^(365/91) − 1. That is 0.04 %/yr more at r = 3.4%, and about 1% of the hurdle. Against R335's
+5.58 %/yr at 2x it changes nothing.

## Next step
For future lanes, use `lab/stats_v2.newey_west_t_overlap` whenever the series is overlapping h-period sums. That
covers the FOUNDATION rule in `docs/guides/FOUNDATION.md:30` and the engine factor mode. Then rerun R280's
cross-margin simulation with `lab/liquidation.iso_liq_move`. That needs a registered rerun, R900, which is the only
open check here that could still change a stated number.
