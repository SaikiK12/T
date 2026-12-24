# PREREG: x_revclimb_v1, how GMX v2 traders climbed to the top, what came before their entries, and how long a climb lasts

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R932
- **Owner (single writer):** Kiro, REVERSE-3 track (branch kiro/rev3-dyn, worktree /projects/sandbox/wt-reverse3)
- **Date registered (UTC):** 2026-12-24
- **Owner request (2026-12-23 evening, French; campaign/briefs/REVERSE3.md):** reverse-engineer the curves and the
  behaviour of the traders who rose to the top: which decision rule they followed during the rise, what public
  information came before their entries, how they sized and managed risk, and how long such a climb lasts. Not copy
  trading: the object is the strategy and the information, never the trader.
- **Track ids:** round R932; forecasts F980-F984 (resolve rows F985-F989 at the read); methods M1339-M1343.
- **Registry row:** as R930 (pattern of commit 6c82a6360), the R932 row and M1339-M1343 are appended once, at the
  read, with the verdict and the trial count of the Multiplicity section. This file and the forecasts are the freeze.

## Question
T1 (decisive at gate 0, on pre): each week, do the 100 GMX v2 accounts with the best trailing 8-week pnl t earn more
over the next 1 and 4 weeks, in units of their own trailing weekly pnl sd, than accounts matched to them on trailing
activity, size and volatility? T1 also reports the week-by-week persistence curve and its half-life. T2, T3 and T4
are labels or gate-0 tests: what point-in-time climbers did during their climb (attribution and behaviour), which
public state preceded their entries (and whether they were positioned before unscheduled jumps beyond chance), and
whether the learned climber policy pays a retail trader after costs, latency and tax.

## What the lab already knows (read for this file; not redone)
- **R930 `x_revtop_v1`** (NULL; FINDINGS and `docs/reviews/rev_top_traders_20261223.md`): the GMX v2 top 100 by
  formation weekly mtm t did not keep winning over the next year (evaluation mean Sharpe -0.081, z -0.96), matched
  look-alikes lost more (DIFF +0.258, z 3.75); 74 of 96 typed top traders were one-side holders; the closed
  10-rule library had in-sample R2 0.02-0.29; no clone was REPRODUCIBLE at 4.5 bp per side, 1 h late, after tax
  against Livret A; 9 of 126,675 small starts reached the top 1% (lift unpowered, REV-REVIEW finding 1). R930 used
  pre only for T4 cohort membership (monthly frames); this lane's T1 primary is on pre.
- **R931 `x_revhl_v1`** (NULL; `docs/reviews/rev_hl_traders_20261223.md`): Hyperliquid top 100 Sharpe +0.71, z 1.44;
  DIFF +0.80, z 3.18; T1 there detected only strong persistence (MDE80 1.41).
- **`docs/reviews/rev_map_20261223.md`**: sources and limits of public trader data. **`docs/methods/adaptive_policy.md`**:
  the lab's dynamic results (R233 NULL, R600 NULL, DYN1/M600, R810 NULL0), cited by R933.
- **Literature used for the design (not re-read in full here):** behavioural cloning as the simplest inverse
  reinforcement learning (Pomerleau 1991; Ng and Russell 2000); Sharpe (1992) returns-based style analysis; Fung and
  Hsieh (2001) trend-following signatures; Shefrin and Statman (1985) and Odean (1998) disposition effect; Thaler
  and Johnson (1990) house money; Barber and Odean (2000) overconfidence and trading frequency; Barber, Lee, Liu and
  Odean (2014) day-trader persistence; Grinblatt and Titman (1993) timing versus selection decomposition.

## Data (sha256 pinned; the read refuses on a mismatch)
| input | sha256 |
|---|---|
| docs/provenance/rev3_gmx_20261224.json (every file of data/rev3_gmx_20261224, combined d5ed8ae2...) | 4a3fa48cde1e18746094be342a37e29b5043eef48af1487aa3a7f06ee3241dba |
| docs/provenance/rev_gmx_20261223.json (R930's folder: fills of the 290 held plan accounts) | 9db60631d628b79ed306ff6c9ba697b768045b4cd4d876e2802e207457e300d5 |
| docs/provenance/rev_px_20261223.json (R930's market config and alt 1h klines 2024-08..2026-09) | 9d0a605d96388e1427485c1a649c43fe9bca4493cc98eb5420cf86f4047136b0 |
| docs/provenance/binance_1m.json (BTC/ETH 1m zips behind market/state_hourly) | 66f271759783afc3df8aedce82dd181a401390f0c2e7b305763fea8c65a63bbf |
| docs/provenance/allvenue_funding.json (Binance hourly funding) | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| docs/provenance/macro_calendar.json (release times) | d88788949872847e1aea96fc9cf77d0c4991f5ec8d9ace6620432c8c08311996 |
| lab/rev3data.py (grid, panel, climbers, matching) | 50e92737c18a38828de5befd1026a0d333e1bf1c377b25e53b68f891936719af |
| scripts/rev3_data.py (fetch and build) | 8271e835dc86014421a78d5f7557e27ef650d408e3433824bad534cf148fa8fb |
| lab/revclimb.py (this lane's frozen T1 functions) | eabe82815e204be0083c782e53f041b7365614efe6e791355a57ada313cbe09e |
| lab/revdyn.py (imported by the power script) | d8757a9d80e2313a2bf0f8491dd1cb49f70701b578f2eadae1b24c8b4b0c1e19 |
| lab/revtop_clone.py (R930, frozen: rules, exposure, clone_leg, costs, tax) | 891e17162a3147ab6457e8c1d3a04be67d3ec43557c565f457eade6dcef7db0f |
| lab/revgmx.py (R930, frozen: units, interface pnl) | dd1efa21ef3e49f0035714352b0efd1233fe6df52a4a98653b6f4c24ac6e5488 |
| scripts/rev3_power.py (power, pre rows only) | 75294ffd1145667066f87374651e10836cd0764943554a2983847b41ab1b8e58 |
| tests/test_revclimb.py (known-answer tests) | 4f5aee14b2fa4b029c9d1ecd29bbde825e8f890235052847ba8f9bf7f05f8fd6 |
| experiments/x_revclimb_v1/power.json | d84f932a8af688c66a4bba4f5ab0486a583ef57f82bcf9f2ae4ae5fae9744366 |

- **Venue and source.** GMX v2 on Arbitrum: the indexer's `periodAccountStats` frames (every account with a record,
  losers and idle holders included) and TradeAction / PositionChange rows, as fetched and checked by REV3-DATA
  (`campaign/handoffs/REV3-DATA.md`): weekly pre frames equal the held monthly pre frames within 1% for all 146,950
  accounts; new fills match the frame volume within 1% for 952/952 accounts.
- **Market state.** `data/rev3_gmx_20261224/market/state_hourly.parquet`: BTCUSDT and ETHUSDT hourly bars from the
  provenance-checked Binance 1m zips, every value known at its bar's close (returns, volatility, z_1h, volume, taker
  share, settled funding, basis, macro flags, 4-sigma jumps with and without a release within 1 hour).
- **Market map (T2-T4).** R930's map: `data/rev_px_20261223/config/markets.ts` and `symbol_map.json` (GMX market
  address to index token and Binance symbol; `scripts/run_x_revtop.py` parser). Alt markets use
  `data/rev_px_20261223/um_1h` (2024-08..2026-09); before 2024-08 only BTC and ETH markets enter T2's attribution.

## Windows and the data cut (fixed by REV3-DATA before any outcome statistic)
- **Grid:** 165 weeks with no gap (`lab/rev3data.week_grid`). pre weeks 0-60 (2023-08-01..2024-10-01, 61 x 7 days);
  formation 61-112 (2024-10-01..2025-10-01; week 112 has 8 days); evaluation 113-164 (2025-10-01..2026-09-30T00:00Z;
  2026-09-30 is not scored).
- **T1 on pre keeps every outcome inside pre** (REV3-DATA open point 1, decided here): a selection week w enters the
  pre cell of horizon h only if w + h <= 60, so no pre outcome reaches 2024-10-01. Selection weeks: h = 1: w = 7..59
  (53); h = 4: 7..56 (50); h = 13: 7..47 (41); h = 26: 7..34 (28). Trailing windows may reach back into the previous
  segment (past information); a cell belongs to the segment holding all its outcome weeks.
- **Reads are bounded at read time:** the panel with pyarrow filters on `week` (pre cells read `week <= 60` only);
  fills and positions with `ts < 1790812800`; klines `t < 1790812800000`; funding `hour` and `settle_ms` both
  `< 1790812800000`; macro releases before 2026-10-01. Never load-then-drop. No row at or after 2026-10-01.
- **Seen windows.** Formation and evaluation were read by R930 as yearly aggregates of trader pnl, so every new
  statistic on them is gate 0 (replication labels). Pre is fresh for these questions.

## Universe and point-in-time rules
- **T1:** every account of the panel, at each selection week, by the eligibility rule below. No survivor filter: an
  account with no later frame row earns 0 and keeps its place.
- **T2-T4 climbers:** `cohorts/climb_events.parquet` (861 events by 692 accounts: pre 270, formation 393,
  evaluation 198), entering the trailing 13-week top 1% of the ranking universe (trailing 13-week volume >= 10,000
  USD) after 13 weeks outside it, entries from week 25, identified with ranks up to the entry week only.
  `cohorts/matched_controls.parquet`: 5 non-climbers per event (seasoned: same active-week stratum, nearest on
  behaviour of e-25..e-13; new: same first active week s, nearest on max capital and volume of week s).
- **Disclosed limit (REV3-DATA open point 4):** a new climber's matching week s lies inside the climb window
  (e-12..e), so new-climber contrasts can share early-climb information with the control choice.
- **Fills coverage:** every climber and its rank-1 control (1,242 accounts); 952 fetched in
  `data/rev3_gmx_20261224/fills|positions`, 290 held in `data/rev_gmx_20261223/fills|positions`. Rows are used only
  inside each account's event spans [e-25, e+13] (`fetch_plan.csv` t0/t1). REV-DATA's 960 are never reached through
  `sample.csv` (outcome-selected on formation).

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, units | Window and close rule | Available by decision time? | Vintage | Missing-value rule |
|---|---|---|---|---|---|---|
| weekly mtm pnl m = q + U(next) - U(start) | frame realized fields, start unrealized | GMX indexer, USD | grid week [from, to) | yes, at the week end | point-in-time | no row: 0 |
| t = mean / sd x sqrt(8), sd (ddof 1) | m over w-7..w | derived | trailing 8 weeks | yes, at week w end | point-in-time | sd 0: not eligible |
| active weeks, volume, max capital (w-7..w) | volume, closedCount, maxCapital | indexer | trailing 8 weeks | yes | point-in-time | none |
| outcome y = clip(sum m(w+1..w+h) / (sd sqrt(h)), +-10) | m, sd | derived | w+1..w+h | outcome | point-in-time | no row: 0 |
| hourly exposure E (signed USD per market) | size_after_usd, is_long of PositionChange | indexer | last change at or before the hour end | yes | point-in-time | no position: 0 |
| state features s_t (13, below) | Binance 1m bars, funding, spot; macro calendar | pool, provenance-checked | bar closed by the hour end (z uses sd to the previous bar) | yes | public archive | missing: the row is dropped from model fits |
| unscheduled jump | z_1h, macro_within_1h | derived | the jump bar | outcome of the event study only | public | none |

## T1 (decisive at gate 0, on pre): how long a climb lasts (`lab/revclimb.py`)
- **Eligibility at week w (E_w):** at least 6 active weeks (volume > 0 or a closed position) of the 8 weeks w-7..w,
  trailing 8-week traded volume >= 10,000 USD (REV3-DATA's dust floor, a volume-only rule), and sd > 0. On pre,
  |E_w| is 222-749 (median 659; `power.json`), so the top 100 is about the top 15% of E_w, not an elite.
- **Score and top group:** t as above; T_w = the first 100 of E_w by t (ties by account id).
- **Matched controls:** for each top account, its 5 nearest accounts of E_w outside the top 100, with the same active
  week count (6, 7 or 8), by z-scored Euclidean distance (that stratum's pool sd) on log1p(volume), log1p(max
  capital) and asinh(sd / 1,000) of w-7..w, with replacement. The pool is E_w minus the top 100, not R930's top
  250: E_w can hold 222 accounts, and a top-250 exclusion would empty it. On pre every top slot gets 5 controls
  (5,300 of 5,300; `power.json`).
- **Outcome (risk-adjusted pnl):** y = clip(sum of m over w+1..w+h / (sd_w x sqrt(h)), -10, 10), each account's
  later pnl in units of its own trailing weekly sd (the ex-ante risk). USD sums are a label.
- **Statistics per selection week:** TOP_{w,h} = mean y of T_w (raw); CTRL_{w,h} = mean over T_w of its controls'
  mean y; D_{w,h} = TOP - CTRL (excess), over top accounts with at least one control.
- **Test:** for h = 1 and h = 4 on pre, the mean of D_{w,h} over the selection weeks, Newey-West se (Bartlett, lag
  h - 1 + floor(4 (n / 100)^(2/9)): 3 for h = 1, 6 for h = 4), one-sided p = P(T_{n-1} >= mean / se). Holm over
  the two p-values.
- **Rule (`revclimb.t1_verdict`):** PASS if both means > 0 and both Holm-adjusted one-sided p < 0.05. REVERSAL
  (label) if both means < 0 and both Holm-adjusted lower-tail p < 0.05. Otherwise NULL.
- **Persistence curve and half-life:** on the common selection weeks of each segment (pre 7..34, formation 60..86,
  evaluation 112..138), per later week k = 1..26: excess e_k = mean over weeks of [mean_top clip(m_{w+k} / sd, +-10)
  - mean over top of the controls' mean], and raw r_k = the top's mean alone (`revclimb.week_curve`). Fit
  c_k = a rho^(k-1) by least squares (rho on a 0.001 grid, a in closed form; `fit_decay`); half-life = ln 0.5 / ln
  rho weeks (0 when a <= 0; at most 692 weeks at rho = 0.999). 95% CI: moving-block bootstrap of selection weeks
  (block 4, 1,000 draws, seed 20261224; `boot_half_life`). Reported for excess and raw, in sd units and in USD.
  The cumulative cells h = 1, 4, 13, 26 are reported beside the curve.
- **Replication labels (gate 0):** the same cells, curve and half-life on formation (selection weeks 60..112-h) and
  evaluation (112..164-h). They never change the verdict.
- **Labels (Holm across any quoted as significant):** L1 USD outcome (diff_usd) for h = 1, 4; L2 pre h = 13 and 26;
  L3 formation and evaluation replications (h = 1, 4, 13, 26); L4 BTC beta: D_{w,1} regressed on BTC's return over
  week w+1 (closes at the week boundaries from market/state_hourly), intercept and NW t; L5 the raw curve's half-life;
  L6 clip at +-3 instead of +-10 (h = 1, 4); L7 top 50 (h = 1, 4).
- **Size check (placebo, pre, `power.json`):** 40 placebo groups of 100 random accounts of E_w outside the top 100,
  matched by the same rule: one-sided p < 0.05 in 2.5% (h = 1) and 2.5% (h = 4) of replicates; near-top placebos
  (ranks 101-400) 0%; no placebo T1 PASS in 80. The NW t is not anti-conservative here.

## T2 (labels, Holm within the family): climb anatomy and mentality
- **Events:** the 861 climb events; the climb is weeks e-12..e, the pre-climb e-25..e-13, the follow-up e+1..e+13.
  Contrasts: climb against the same account's pre-climb (seasoned climbers) and follow-up, and climb against the
  matched controls' same weeks (rank-1 control for fill measures; all 5 for frame measures).
- **Attribution (fill-covered events; hourly exposure E_{m,h} in USD from position changes, r_{m,h+1} the next hour's
  close-to-close return of the mapped Binance symbol):** P = sum_m sum_h E_{m,h} r_{m,h+1} (price pnl) splits
  exactly into BETA = sum_m Ebar_m beta_m R_BTC; SELECTION = sum_m Ebar_m (R_m - beta_m R_BTC); TIMING_SIGN =
  sum_m sum_h (s_{m,h} Abar_m - Ebar_m) r_{m,h+1}; SIZING = sum_m sum_h s_{m,h} (|E_{m,h}| - Abar_m) r_{m,h+1}, with
  Ebar_m the mean signed exposure over the climb hours, Abar_m the mean |E|, s the sign, R_m the summed return and
  beta_m the OLS beta of r_m on r_BTC over the 30 days before the climb start (BTC: 1). Residual = frame mtm pnl - P
  (fees, funding, impact, unmapped markets), reported. Shares of P per component, medians and pooled.
- **Behaviour (the "mentality"):** leverage = notional-weighted mean of size_after_usd / collateral_after_usd at
  position changes; concentration = time-mean Herfindahl of |E| across markets; pyramiding = share of increase fills
  into a position whose mark (last close) is above its average entry (long; below for short), martingale = the same
  into a losing position; disposition = median hours held of positions closed at a loss over those closed at a gain
  (positions by `position_lifecycle_id`); house money = OLS slope of the next week's log volume change on 1{m_k > 0}
  within the window (frames, every event); frequency = fills per active week (fills) and closed positions per active
  week (frames, every event).
- **Base rate:** share of climbs that end within 13 weeks (e+1..e+13) in a liquidation (any order type 7 fill;
  fill-covered events) or a drawdown above 50% (frames, every event: min over k <= 13 of the cumulative mtm pnl from
  e+1 <= -0.5 x the largest max capital of e-12..e), Wilson 95% intervals, by segment and new/seasoned.
- **Tests:** paired sign-rank (climb vs own pre-climb, climb vs follow-up) and matched differences (climb vs
  controls, Wilcoxon), two-sided, Holm across the behaviour measures and contrasts within each segment.

## T3 (labels): the information set
- **Entry-state model:** per account and hour of the climb window, in BTC and ETH markets, the label a in {buy fill,
  sell fill, none} (buy: raises long or cuts short; R930's `fill_direction`), from 13 state features at the last
  closed bar: r_1h, r_4h, r_24h, r_7d, r_30d, rv_24h, z_1h, z_log_volume, taker_buy_share, funding_24h_mean_settled,
  basis_dev_30d, macro_within_1h, and the hour of day (sin, cos counted as one feature pair). Models: multinomial
  logistic regression (standardized features, L2, C = 1.0, lbfgs, max_iter 1000) and HistGradientBoostingClassifier
  (max_iter 200, learning_rate 0.05, max_depth 3, l2 1.0, random_state 20261224). Fit: formation climbers, grouped
  5-fold cross-validation by account (GroupKFold); out of time: trained on all formation climbers, scored on
  evaluation climbers and (backward) pre climbers. Metrics: multiclass log-loss skill over the class-frequency model,
  and AUC of buy against sell among fill hours. Attributions: logistic coefficients and permutation importance on
  held-out folds (SHAP is not installed in the shared venv; permutation importance replaces it, disclosed).
- **Pre-jump positioning event study:** jumps = hours with |z_1h| > 4 and no macro release within 1 hour
  (`jump_4sd_unscheduled`), BTC and ETH. For each fill-covered climber, Q = sum over its BTC/ETH increase fills f
  opened in [t_J - 6 h, t_J - 1 h] before a jump J in the same symbol of d_f x size_f x r_J (jump bar return),
  divided by the climber's climb-window mtm pnl; pooled Q = sum of the numerators over the sum of |climb pnl|.
  Null: each account's fill times shifted by one uniform circular offset inside its own climb window (pattern
  kept), 1,000 draws, seed 20261224; p = share of draws with pooled Q >= observed. Also the count of correctly
  signed pre-jump entries against the same null. Per segment. A result beyond chance means entries ahead of
  unscheduled news that public data cannot reproduce: it is reported as a possible private-information edge, never
  pursued.
- **Candidate event:** positioning of climbers (all windows, fill-covered) in the 6 hours before the 2025-10-10
  tariff post and crash (the first unscheduled jump hour of 2025-10-10 in BTC), descriptive only.

## T4 (gate 0): the decoded strategy as a strategy
- **Policy model:** per formation climber, hour of its climb window and market (BTC, ETH), the class of its signed
  exposure at the hour end in {long, flat, short}, on the T3 state features, multinomial logistic regression with the
  T3 settings, trained once on all formation fill-covered climbers' climb hours (no tuning).
- **Model file:** the read trains it before any evaluation-window row is read and writes
  `experiments/x_revclimb_v1/results/policy_model.json` (classes, coefficients, intercepts, feature means and sds);
  its sha256 goes to `results/policy_model.sha256` and is printed; the runner refuses to retrain when the file
  exists. Disclosed: the model was not trained at this freeze, so its hash is not in this file; the training data,
  features, settings and code path are, and the fit is deterministic.
- **Strategy:** position per symbol = P(long | s) - P(short | s) at the bar close, filled one bar later
  (`revtop_clone.clone_leg(delay=1)`), 4.5 bp of notional per side x {1, 2, 3} (Hyperliquid tier 0), Binance funding,
  equal-weight BTC + ETH book at 1x notional per leg. GMX's own fee (0.04-0.06% per side) as a sensitivity row at
  6 bp per side.
- **Windows:** evaluation (decisive at gate 0), formation (its own in-sample result), pre (a backward out-of-time
  label, said so).
- **Verdict on evaluation (R930's T3 rule):** REPRODUCIBLE if the after-tax 1x net (x (1 - 0.314) when positive)
  > 1.70%/yr (Livret A) and the 2x-cost net > 0 and the weekly NW t (lag 4) >= 2.0; BELOW_HURDLE if positive but not
  REPRODUCIBLE; LOSS if the 1x net <= 0. Also against cash (1.13 bp/day) and the stake bar (1.52 bp/day); BTC beta
  reported.

## Power (pre rows only; `scripts/rev3_power.py` -> `power.json`)
- Placebo groups (random, 40 replicates): se of mean D 0.024 (h = 1, median; max 0.033) and 0.028 (h = 4; max 0.046)
  in trailing-sd units. Near-top placebos (ranks 101-400): 0.027 (max 0.039) and 0.036 (max 0.060).
- **MDE80** (one-sided 2.5%, the Holm worst case): h = 1 0.068-0.076 sd units (0.111 at the largest se), h = 4
  0.079-0.104 (0.171). A top group that keeps 0.1 sd a week of edge over its look-alikes is detectable; a NULL rules
  out edges above about 0.11 (h = 1) and 0.17 (h = 4) sd units.
- T2/T3/T4 are labels or gate 0; their sizes are fixed by the event counts (861 events; 1,242 fill-covered accounts).
- No top-group outcome, no expert mean and no statistic linking a selection to later pnl was computed or printed.

## Multiplicity
- **Decisive family:** T1 on pre, two hypotheses (h = 1, 4) under Holm. T2-T4 cannot make the lane pass.
- **Trials for the R932 row:** T1 2 + labels L1 2, L2 2, L3 8, L4 1, L5 1, L6 2, L7 2 = 20; T2 8 behaviour measures
  x 2 contrasts x 3 segments = 48, attribution 4 components x 3 segments = 12, base rate 3 = 63; T3 2 models x 3
  scoring sets = 6, jump test 3 segments, candidate event 1 = 10; T4 3 windows x 3 costs = 9. Planned total 102;
  any post hoc variant is added to the row.
- **Program trials so far:** 9,789,146 (`registry.program_trials('registry/rounds.csv')`, 2026-12-24). The raw
  program sum is bookkeeping, not an effective independent-test count or a cross-family correction.

## Forecast (outside view, written before the freeze)
- **Family pass share** (`scripts/base_rates.py --family xsec --power 0.5`, 2026-12-24): xsec 0.17 (21 decided).
  The nearest tests, R930 and R931, are NULL at the yearly horizon, but both found DIFF > 0 (top above look-alikes).
- **Prior pi = 0.40** that the top keeps an excess above the MDE at 1 and 4 weeks: steady earners (carry, holders)
  have high 8-week t and keep earning for a while, and the controls share their volatility; against it, R930's top
  did not persist over a year and an 8-week t also selects lucky streaks. Power about 0.8 at the MDE.
- **P(PASS) = 0.40 x 0.8 + 0.60 x 0.025 = 0.34**, PPV about 0.96. Written as 0.35.
- **Forecasts (registry/forecasts.csv, in the freeze commit):**
  - F980 R932-T1: T1 PASS on pre. p = 0.35.
  - F981 R932-T1-HL: the fitted half-life of the pre excess curve is at most 4 weeks. p = 0.55.
  - F982 R932-T4: the learned climber policy is REPRODUCIBLE on evaluation. p = 0.05.
  - F983 R932-T3-JUMP: pooled pre-jump positioning beats its shuffled null at p < 0.05 in at least one segment. p = 0.20.
  - F984 R932-T2-BLOWUP: at least 20% of all climbs end in a liquidation or a drawdown above 50% within 13 weeks. p = 0.35.

## Evidence lineage and admission
- Canonical method ids: M1339 (weekly skill re-selection persistence and half-life against matched controls),
  M1340 (climb attribution: beta, selection, timing, sizing), M1341 (climb behaviour: leverage, pyramiding,
  disposition, house money, frequency; blow-up base rate), M1342 (entry-state model and pre-jump positioning event
  study), M1343 (learned climber policy as a retail strategy). Parents: M1330-M1333 (R930), M1334-M1338 (R931).
- Samples already seen: REV3-DATA built the panel, cohorts and fills with selection variables only; R930 read
  formation and evaluation as yearly aggregates. Fresh: pre for every question here.
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This is a description and
  persistence lane, not a money gate: met: an 80%-power calculation, a dependent null (NW across weeks; placebo
  size check), a strict clock (windows fixed before any outcome); not applicable: leave-two-coins-out (units are
  accounts). No across-family selection control: T2-T4 patterns stay exploratory. This file authorizes no reserved
  read and no order.

## Read procedure
- The read step writes `scripts/run_x_revclimb.py` and, for T2-T4, a new module `lab/revclimb_labels.py` with its own
  known-answer tests, tested on synthetic data and selection variables only. The runner calls
  `lab.prereg.verify("experiments/x_revclimb_v1/PREREG.md")` first, checks the sha256 table above and every
  data/rev3_gmx_20261224 file it opens against its provenance, refuses if `results/.read_started` exists, then
  creates it, runs T1 on pre first (reading `week <= 60` only), then the replications, T2, T3 and T4 (training the
  policy model before any evaluation row), writes `results/` and prints the T1 verdict.
- Gate-0 read command: `cd /projects/sandbox/wt-reverse3 && OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_revclimb.py read`.
- `lab/revclimb.py` is used as frozen; a bug goes into a new versioned module with an impact note, and a verdict
  that could flip is a new lane.
- At the read: append R932 (one row, trials as above plus any post hoc), M1339-M1343, resolve rows F985-F989.

## Stop rules
- One read. No new score, group size, control rule, outcome, clip, horizon, window, feature, model setting or cost
  after the read starts; anything else is post hoc and labelled so in FINDINGS.
- A T1 NULL is recorded with the same care as a PASS. No real order, key or money.
