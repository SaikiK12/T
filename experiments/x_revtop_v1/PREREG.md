# PREREG: x_revtop_v1, do GMX v2 top traders keep winning, what do they do, and can a retail trader copy it?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R930
- **Owner (single writer):** Kiro, REVERSE track (branch kiro/rev-track, worktree /projects/sandbox/wt-reverse)
- **Date registered (UTC):** 2026-12-23
- **Owner request (2026-12-23, French, paraphrased in campaign/briefs/REVERSE.md):** look at top traders' public
  trades and positions, work out which strategy they run and what they predicted, whether a person without their
  costs, latency or capital could reproduce it, and what the traders who grew from a small account did.
- **Track ids:** round R930; forecasts F950-F957; methods M1330-M1333 (appended with the round row at the read).
- **Registry row:** following the freeze pattern of commit 6c82a6360, the R930 row is appended once, at the read,
  with its verdict and the trial count of the Multiplicity section. This file and the forecasts are the freeze.

## Question
T1 (decisive): do the 100 GMX v2 accounts with the best formation-window risk-adjusted pnl (2024-10-01..2025-09-30)
earn a positive risk-adjusted pnl in the evaluation window (2025-10-01..2026-09-29) and more than accounts matched to
them on activity and size? T2, T3 and T4 are labels: what the top accounts do (cloning against a closed library of
known rules, markouts and timing for the rest), whether each cloned rule pays a retail trader after costs, latency and
French tax against Livret A (1.70%/yr), and how often a small account becomes a top or large one.

## What the lab already knows (read for this file; not redone)
- **M065** (`registry/methods.csv`, BLOCKED): Hyperliquid top-trader persistence and mirror. The info API has no
  leaderboard request, the stats-data leaderboard is today's ranking only, `userFillsByTime` keeps the 10,000 most
  recent fills. REV-MAP (`docs/reviews/rev_map_20261223.md`) found 26 pre-cut Wayback captures; this lane does not use
  them (GMX is primary) and does not edit M065.
- **R561 `okx_leads_v1`** (other session, REGISTERED/PENDING, 14 trials): OKX copy-trading leads' style before
  2026-10-26 against their later pnl ratio. Its outcome rows are after the cut; this lane opened none of its files.
- **R560 `hl_winners_v1`** (other session, REGISTERED/PENDING): Hyperliquid's largest accounts from 2026-10-19
  snapshots; post-cut rows, not opened.
- **R450 `hlvaultsel_v1`** (NULL): Hyperliquid user vaults picked by mean/sd of past 180-day returns lost
  -23.21%/yr at 1x (excess NW t -2.26); the 2025-09-30 picks lost 35.2% in a month (TAPTRADE -98%). Lesson used
  here: a smooth past record can be a sold tail; the outcome must keep blow-ups and quitters (no survivor filter).
- **R205 `xvenue_v1`, R211 `posfam_v1`, M127, M129** (NULL): aggregate "top traders vs crowd" ratios on Gate,
  Binance and MEXC added nothing. They used venue aggregates, not per-account records; this lane is per account.
- **M164, M166** (priors, not tests): under 1% of day traders are predictably profitable; copy trading raises risk
  taking (Apesteguia, Oechssler and Weidenholzer 2020); marketing claims such as "93% of copiers profitable".
- **Literature used for the design** (not re-read in full here): Barber, Lee, Liu and Odean (2014, Taiwan day
  traders: a small top group persists net of fees, ranked on the prior year); Coval, Hirshleifer and Shumway (2021,
  individual investors' persistence, ranked on past performance); Fama and French (2010) and Kosowski, Timmermann,
  Wermers and White (2006) on luck versus skill with t-statistic rankings and bootstraps; Barras, Scaillet and
  Wermers (2010) on false discoveries among many funds; Peng, arXiv 2611.27988 (Hyperliquid blow-ups of large
  accounts, cited in R561's PREREG); Dorfleitner et al. (2018, social trading: the highest past returns lead to
  losses).

## Data (sha256 pinned; the read refuses on a mismatch)
| input | sha256 |
|---|---|
| docs/provenance/rev_gmx_20261223.json (every file of data/rev_gmx_20261223, combined 5ef8ac17...) | 9db60631d628b79ed306ff6c9ba697b768045b4cd4d876e2802e207457e300d5 |
| lab/revgmx.py (units, interface pnl definition) | dd1efa21ef3e49f0035714352b0efd1233fe6df52a4a98653b6f4c24ac6e5488 |
| scripts/rev_gmx_fetch.py (fetch and build, windows) | ba5fc59b503efe130ec026a7e3383c4952a618798201b264ca8a0626071e7c71 |
| lab/revtop.py (this lane's T1 and T4 functions) | f4f0db527e9bfcb9618bbb66ece6b86e621ea37e70f9a81ee6f62f2f3a1225d8 |
| scripts/x_revtop_power.py (formation-only power) | 43ceacc67217615ac591294419e139d7b2625d4de4dff68907bc82d41dfe9b0c |
| tests/test_revtop.py (11 known-answer tests) | 6bd8afbc0a625b0634ba4204ffd0b60ce0682861b908c0ee965bc86525664498 |
| experiments/x_revtop_v1/power.json | f3c722983ac48052cbbd165a7a54c8c9bc54923656157993dd5be84d2c62171f |
| data/rev_gmx_20261223/windows.json | aac907cc0bc5606110e4581ad456d9d04ecc9387e89ed5dc102556a6bf67ccdb |
| data/rev_gmx_20261223/sample.csv | fe1d8f4bc1edf56714ed67bf721e703d5de42d0a5f3b6d62590b034de245b677 |
| data/rev_gmx_20261223/account_code.csv | 1a77dcb15dc2e799cc1c1fdae812cb65c650b3b3fbb593aae6ddd0f8463b3dcc |
| docs/provenance/klines_1h.json (pool, BTCUSDT and ETHUSDT 1h) | 55e45182aade91c169b5a58b94ea9c831a64bc7753828fd276b7c94ed26e8de6 |
| docs/provenance/klines_1m.json (pool, BTC/ETH/SOL USDT 1m) | 8bd9a1236948344161bc651a6c6eb08d0af7b3f3703556a2a7d770b63d152e73 |
| docs/provenance/binance_1m.json (pool, BTC/ETH spot and USD-M 1m zips) | 66f271759783afc3df8aedce82dd181a401390f0c2e7b305763fea8c65a63bbf |
| docs/provenance/allvenue_funding.json (pool, Binance hourly funding) | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| docs/provenance/macro_calendar.json (pool, release times) | d88788949872847e1aea96fc9cf77d0c4991f5ec8d9ace6620432c8c08311996 |

- **Venue and source.** GMX v2 on Arbitrum. Account records are the indexer's `periodAccountStats` (server-side, from
  raw on-chain events; every account with a record in a window, losers and idle holders included). Fills and position
  changes come from the indexer's TradeAction and PositionChange entities. REV-DATA checked 24/24 formation fills
  against Arbitrum receipts and the frame's realized pnl against summed fill basePnlUsd on 960/960 accounts.
- **Fetched at the read (static facts, URL, fetch time and sha256 recorded in the read's results):** the market and
  token configuration `https://raw.githubusercontent.com/gmx-io/gmx-interface/release/sdk/src/configs/markets.ts` and
  `.../sdk/src/configs/tokens.ts` (paths seen in REV-DATA's `raw/doc_gmx_interface_tree`), for market address to
  index token symbol and decimals.
- **Fetched at the read (prices, bounded):** Binance USD-M 1h klines from `data.binance.vision` monthly zips
  `futures/um/monthly/klines/<SYM>/1h/<SYM>-1h-<YYYY-MM>.zip`, months 2024-08..2026-09, for the mapped index tokens of
  the T2 markets that are not BTC or ETH. They go to a new folder `data/rev_px_<YYYYMMDD>/` with a manifest and
  `docs/provenance/rev_px_<YYYYMMDD>.json`. Symbol rule: `<SYM>USDT`, else `1000<SYM>USDT`; WBTC and BTC map to
  BTCUSDT, WETH to ETHUSDT; anything else is unmapped, excluded from T2 and T3, and its volume share is reported.

## Windows and the data cut (fixed by REV-DATA before any evaluation statistic)
- **pre** 2023-07-01..2024-09-30 (monthly frame windows), **formation** 2024-10-01 00:00Z..2025-10-01 00:00Z
  (53 windows: 52 x 7 days + 1 day), **evaluation** 2025-10-01 00:00Z..2026-10-01 00:00Z (same layout).
- **Scored evaluation:** weeks 0..51, 2025-10-01 00:00Z..2026-09-30 00:00Z. Week 51 is marked to market with the
  start-of-window unrealized state of window 52 (2026-09-30 00:00Z); window 52's own pnl is not scored, because its
  end state (2026-10-01 00:00Z) is at the cut.
- **Reads are bounded at read time:** frames with pyarrow filters `from >= start` and `to <= end`; fills and position
  changes with `ts < 1790812800` (and the segment's bounds); klines with `t < 1790812800000`; funding with
  `hour < 1790812800000` and `settle_ms < 1790812800000`; macro releases before 2026-10-01. Never load-then-drop.
- No current leaderboard, current copy-trading page or any row at or after 2026-10-01 is read.

## Universe and eligibility
- **Formation accounts:** the 34,958 accounts with a formation record (`power.json`).
- **Eligible for T1:** at least 8 active formation weeks (volume > 0 or a closed position in the week) and a
  defined score: 4,935 accounts. Contract accounts and EIP-7702 delegations stay in (they are traders too); the top
  100 holds 2 plain contracts and 27 EIP-7702 accounts (label L4 drops them).
- **Membership is point-in-time:** eligibility, ranks and matches use formation records only. No survivor filter:
  an account with no evaluation record earns 0 and keeps its place in its group.

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, units | Window and close rule | Available by decision time? | Vintage | Missing-value rule |
|---|---|---|---|---|---|---|
| weekly mtm pnl m_k = q_k + U_{k+1} - U_k | realizedPnl, realizedFees, realizedSwapFees, realizedPriceImpact, realizedSwapImpact, positiveFundingFeesUsd, startUnrealizedPnl, startUnrealizedFees | GMX indexer periodAccountStats, USD | [from, to), `to` excludes the day starting at `to`; U at window starts | yes: formation ends 2025-10-01 00:00Z, U_end from boundary_20251001 | point-in-time (server recomputes from events) | no record: q = 0, U = 0 (idle holders have records) |
| score t_w = mean(m) / sd(m) x sqrt(53) | m_k, 53 windows, zeros where absent | derived | formation | yes | point-in-time | sd 0: not eligible |
| active weeks, volume, capital scale (median weekly maxCapital over active weeks) | volume, closedCount, maxCapital | indexer, USD | formation | yes | point-in-time | none |
| evaluation t of an account | m_k over the 52 scored weeks | derived | evaluation | outcome | point-in-time | no record: 0; no variation: t = 0 |
| weekly return on capital r_k = clip(m_k / maxCapital_k, -1, 1) | m_k, maxCapital | derived | per week | outcome (labels) | point-in-time | maxCapital 0: r = 0 |
| cost_k = fees + swap fees + max(0, -(price impact + swap impact)) | realized fields | indexer | per week | outcome (2x, 3x labels) | point-in-time | none |
| exposure E (signed net USD size per market and hour) | sizeInUsd after each change, isLong | PositionChange | last change at or before the hour end | yes | point-in-time | no position: 0 |
| rule signals (T2 library) | Binance USD-M 1h closes, Binance funding, Binance spot/USD-M 1m (basis) | data.binance.vision, pool | computed from bars closed by the hour end | yes | point-in-time public archive | missing bar: signal 0 |
| market listing time | first ts per market over all fills and position changes on disk (pre included) | GMX indexer | from 2023-07 | yes, within the 960-account sample | sample-based (disclosed) | none |

## T1 (decisive): skill persistence against a matched control
- **Score and top group.** Rank eligible accounts by t_w (formation weekly mtm t, ties by account id). Top group =
  the first 100. The top 250 by this score equal REV-DATA's `in_top_t250` set exactly, so every T1 top account has
  fills and position changes on disk (`power.json`: `top250_equals_rev_data_top_t250` true).
- **Matched control.** Pool = eligible accounts outside the top 250 (4,685). For each top account, its 5 nearest pool
  accounts by Mahalanobis distance (pool covariance) on log(1 + formation volume), log(1 + capital scale) and active
  weeks, with replacement (`lab/revtop.match_controls`). Formation balance (standardized mean differences top vs
  controls): volume 0.007, capital scale 0.015, active weeks 0.005.
- **Outcome.** Each account's evaluation t = mean / sd x sqrt(52) of its 52 scored weekly mtm pnl values (USD),
  that is its annualized Sharpe ratio of weekly pnl, net of the fees, impact, borrowing and funding it actually paid.
  No record or no variation: 0.
- **Statistics** (`lab/revtop.boot_t1`): TOP = mean evaluation t of the 100; CTRL = mean over the 100 of their 5
  controls' mean t; DIFF = TOP - CTRL. Standard errors from a moving-block bootstrap of evaluation weeks (block 4,
  2,000 draws, seed 20261223), weeks drawn jointly for every account so common market weeks stay together.
  z_top = TOP / se_top, z_diff = DIFF / se_diff.
- **Rule (intersection-union; `lab/revtop.t1_verdict`):** PASS if TOP > 0 and z_top >= 2.0 and DIFF > 0 and
  z_diff >= 2.0. REVERSAL if z_diff <= -2.0. Otherwise NULL. Both parts must pass, so the rule's size is at most the
  larger one-sided size of the two (about 2.3%), without a further correction.
- **Why no correction for the 4,935 ranked accounts:** the selection uses formation rows only and the test uses
  evaluation rows only, so the null distribution of TOP and DIFF does not depend on how many accounts were screened
  (out-of-sample persistence design, as in Barber et al. 2014 and Fama-French 2010).
- **Labels (reported, never decisive; Holm across L1-L10 if any is quoted as significant):**
  - L1: top 50 and top 250 (same statistics).
  - L2: money view: equal-weight calendar-week portfolio of weekly return on capital r (top, controls, difference),
    mean, NW t (lag 4), x52 simple annualized. MDE80 2.33%/week (`power.json`).
  - L3: costs at 2x and 3x: m_k - (c - 1) x cost_k for c = 2, 3, on TOP/DIFF and on L2.
  - L4: top group without the 2 plain contracts, and without the 27 EIP-7702 accounts (controls unchanged).
  - L5: USD totals of the top group's evaluation mtm and of its controls (mean of 5 per top account).
  - L6: individual skill: one-sided p of each top account's evaluation t (Student t, 51 df); Benjamini-Hochberg
    count at q = 0.10; Barras-Scaillet-Wermers shares (pi0 at lambda 0.5, skilled and unskilled at gamma 0.2) over all
    4,935 eligible accounts from two-sided p.
  - L7: attrition: share of top and control accounts with no evaluation activity, and with a record in week 51.
  - L8: market beta: L2's difference regressed on BTC's weekly return (pool BTCUSDT 1h closes at the window starts,
    `t < 1790812800000`), intercept and its NW t.
  - L9: leaderboard view: top 100 eligible accounts by formation total mtm USD pnl (what GMX's leaderboard shows),
    same statistics as T1.
  - L10: fragility: TOP and DIFF without the 5 top accounts with the largest evaluation t.

## T2 (label): what the top traders do (cloning, markouts, timing)
- **Traders:** the T1 top 100. **Markets per trader:** those holding at least 5% of its formation fill volume, at
  most 5 (largest first), mapped to a Binance symbol as above.
- **Exposure:** E per trader, market and hour (end of hour, UTC) from position changes: the sum over the trader's
  positions in the market of +sizeInUsd (long) or -sizeInUsd (short) of the last change at or before the hour end.
  y = sign(E). Hours: from the trader's first to last position change in the segment.
- **Library of known rules (closed; each a sign in {-1, 0, +1} per market and hour from bars closed by the hour end):**
  1. TSMOM_1d, 2. TSMOM_7d, 3. TSMOM_30d: sign of the trailing 24 h, 168 h, 720 h return.
  4. MR_1h: -sign(1 h return) when |1 h return| > 2 x its trailing 30-day sd, else 0.
  5. MR_1d: -sign(24 h return) when |24 h return| > 1 x the trailing 30-day sd of 24 h returns, else 0.
  6. CARRY: -sign(mean Binance funding of the coin over the trailing 24 h); 0 when missing.
  7. BASIS (BTC, ETH only): -sign(Binance USD-M minus spot 1 h close premium minus its trailing 30-day mean).
  8. BREAKOUT_20d: +1 after a close above the prior 480 h high, -1 after a close below the prior 480 h low, held until
     the opposite break.
  9. CASCADE_FADE: +1 (-1) for 24 h after a 1 h return below -3 (above +3) x its trailing 30-day sd.
  10. LISTING_SHORT: -1 in a market's first 30 days after its first GMX trade on disk, else 0.
- **Patterns without a price rule:**
  - TWO_SIDED (the market-making shape; GMX has no order book, so no maker rebate exists): share of the trader's
    trading hours with both an exposure-increasing and an exposure-decreasing fill in the same market >= 0.20, and the
    AR(1) coefficient of hourly E (pooled over its markets) < 0.5.
  - HEDGED: in >= 50% of the trader's exposure hours it holds opposite-signed exposure (two markets, or long and
    short in one) with |sum E| <= 0.25 x sum |E|.
  - BETA: |mean y over hours with y != 0| >= 0.80 (one direction almost always).
- **Measures per trader:** R2_in = R2 of OLS of y on the 10 signals plus an intercept over formation hours;
  R2_oos = 1 - SSE/SST of the formation coefficients on evaluation hours (traders with evaluation exposure); for each
  rule, agreement A = sum(y x s) / sum|y x s| and coverage C = share of exposure hours (y != 0) where s != 0.
- **Type (frozen order):** TWO_SIDED, then HEDGED, then RULE = the rule with the largest A among rules with
  C >= 0.30, if that A >= 0.30 (its family names the type: TSMOM, MR, CARRY, BASIS, BREAKOUT, CASCADE_FADE, LISTING),
  then BETA (long or short), else UNKNOWN. Typing uses formation hours only.
- **Markouts (every top trader; reported per type, UNKNOWN in full):** for each non-liquidation fill, direction
  d = +1 for a fill that raises long or cuts short exposure, else -1; markout_h = d x (P(t + h) / P(t) - 1) in bp, with
  P the close of the last bar completed before the time. h in {1 m, 5 m, 1 h, 1 d, 7 d} on 1 m bars for BTC, ETH and
  SOL (pool klines_1m), h in {1 h, 1 d, 7 d} on 1 h bars for other markets. Per trader volume-weighted means; group
  means with standard errors clustered by calendar day; formation and evaluation separately. Oracle edge:
  d x (P_B(t) - P_exec) / P_B(t), with P_exec = size_delta_usd / (size_delta_tokens_raw / 10^decimals).
- **Timing:** fills by UTC hour (chi-square against uniform), and the share of fills within +-2 h of a release in
  `data/macro_calendar/releases.csv` against the share of the trader's span within +-2 h of one (lift).
- **Catalog for FINDINGS:** the share of the top 100 in each type, with the types' median R2_in, R2_oos, markouts,
  and their T1 evaluation t.

## T3 (label): can a retail trader reproduce each clone?
- **Clones.** For each RULE type held by at least 3 top traders: each such trader's own best rule run on its T2
  markets. BETA: constant long (or short) of the trader's markets. MIRROR (every top trader, the copy-trading view of
  M065): sign of the trader's own exposure, copied with a delay. Equal capital per (trader, market) leg, 1x notional.
- **Window:** evaluation hours 2025-10-01 00:00Z..2026-09-30 00:00Z (formation run reported beside it, in sample).
- **Latency:** signal at the close of hour h, filled at the close of hour h + 1 (all markets); a 1-minute label for
  BTC, ETH and SOL (filled at the 1 m close one minute after the signal).
- **Costs:** 4.5 bp of notional per side (Hyperliquid tier-0 taker; no maker rebate) at 1x, 9 bp at 2x and 13.5 bp at
  3x; funding paid or received at the coin's Binance hourly rate. The trader's own net is its T1 evaluation return
  on capital (L2's r, mean x 52) at the costs it actually paid on GMX.
- **Hurdle:** the clone's annual net return after French flat tax (x (1 - 0.314) when positive, no loss refund)
  against Livret A 1.70%/yr tax-free (`docs/reviews/eur_base_20261223.md`); also against cash (1.13 bp/day) and the
  stake bar (1.52 bp/day).
- **Verdict per clone family:** REPRODUCIBLE if the after-tax 1x net > 1.70%/yr, the 2x-cost net > 0 and the weekly
  NW t (lag 4, 52 weeks) >= 2.0 after Holm across the families run; BELOW_HURDLE if positive but not REPRODUCIBLE;
  LOSS if the 1x net <= 0.

## T4 (label): from small to top, with a survivorship control
- **Primary cohort (pre -> formation):** accounts whose first monthly record is in 2023-07..2024-07 (137,145) and
  whose largest maxCapital in their first 3 calendar months is <= 1,000 USD: 126,675 small-start accounts
  (`lab/revtop.early_features`; `power.json`).
- **Outcomes in formation:** TOP = formation total mtm pnl (USD) in the top 1% of all 34,958 formation accounts
  (350 accounts; ties by account id); LARGE = a formation weekly maxCapital >= 100,000 USD.
- **Base rates:** P(TOP | small start) and P(LARGE | small start), Wilson 95% intervals. Every small-start account
  is in the denominator; the 119,007 with no formation record count as neither (no survivor filter).
- **Survivorship control:** (a) the survivor-only rate P(TOP | small start, has a formation record), what a view of
  visible accounts suggests; (b) P(small start | TOP), the share of top accounts that started small; (c) the
  lookalike rate (`lab/revtop.lookalike`): for each small-start TOP account, the share of TOP among its 20 nearest
  small-start accounts on standardized early features (log volume, log closed count, win share, leverage, early
  realized return, log early capital); lift = lookalike rate / base rate; (d) the early-feature medians of the
  small-start TOP accounts against all small-start accounts.
- **Replication cohort (formation -> evaluation):** accounts with no pre record whose first formation record is in
  2024-10..2025-06; early = first 3 calendar months from the weekly frame; TOP and LARGE over the 52 scored
  evaluation weeks among all evaluation accounts; the same statistics.

## Power (formation rows only; `scripts/x_revtop_power.py` -> `power.json`)
- REV-DATA's weekly mtm is reproduced by `lab/revtop.panel` on all 318,175 rows (largest difference 9.3e-10 USD).
- T1 primary, bootstrap standard errors on formation weeks 0..51 (block 4, 1,000 draws): TOP se 0.125 (in-sample top
  100) and 0.145 (median of 10 random eligible groups of 100); DIFF se 0.260 (in-sample) and 0.091 (random).
  Using the larger: MDE80 (one-sided 2.5%) TOP 0.41 and DIFF 0.73 in mean annualized Sharpe of weekly pnl; at the
  random-group se the DIFF MDE80 is 0.25. The in-sample top group's large formation t inflates its bootstrap se, so
  0.73 is conservative for a null-like evaluation.
- L2 money view: long-run sd 0.060/week (random groups) and 0.060 (in-sample difference): MDE80 2.33%/week.
- 6.3% of eligible accounts' active weeks reach the +-100% return-on-capital clip (L2 only; T1's primary has no clip).
- T4: 126,675 small-start accounts; 7,668 of them have a formation record; 350 TOP slots.
- No formation mean, no in-sample return and no statistic linking a formation feature to later pnl was printed.

## Multiplicity
- **Decisive family:** T1 only, one hypothesis with two parts (intersection-union). T2, T3 and T4 are labels and
  cannot make the lane pass.
- **Trials for the R930 row:** T1 primary 1 + labels L1-L10 counted as 11 variants (L1 two sizes) = 12; T2 100 traders
  x (10 rules + 3 patterns) = 1,300; T3 up to 12 clone families (10 rules, BETA, MIRROR) x 3 cost levels = 36;
  T4 2 cohorts x 2 outcomes = 4. Total 1,352.
- **Program trials so far:** 9,787,526 (`registry.program_trials`, 2026-12-23, before this row). The raw program sum
  is bookkeeping, not an effective independent-test count or a cross-family correction.

## Forecast (outside view, written before the freeze)
- **Family pass shares** (`scripts/base_rates.py --power 0.5`, 2026-12-23): flow 1 of 17 decided (6%), xsec 3 of 21
  (14%), vaults 0 of 5 (0%), all families 35 of 186 (19%). The nearest past tests (R450, R205, R211) are NULL.
- **Prior that the effect is real (pi) = 0.25:** Barber et al. (2014) found a persistent top group net of fees,
  and on GMX every trader pays the same fee schedule, so a skill edge is not a fee-tier artefact; against it, R450's
  past-record picks lost money and crypto leaders often sell tails (Peng; Dorfleitner et al.).
- **Power at the read:** about 0.8 at the conservative MDE; P(PASS) = 0.25 x 0.8 + 0.75 x 0.023 = 0.22. PPV about 0.92.
- **Forecasts (registry/forecasts.csv, in the freeze commit):**
  - F950 R930-T1: T1 PASS. p = 0.20 (0.22 from the formula, shaded down because TOP > 0 also depends on the
    evaluation year's market direction).
  - F951 R930-T1-TOP: TOP > 0 (sign only). p = 0.50.
  - F952 R930-T1-DIFF: DIFF > 0 (sign only). p = 0.62.
  - F953 R930-T2: at least half of the top 100 are typed UNKNOWN. p = 0.40.
  - F954 R930-T3: at least one clone family is REPRODUCIBLE. p = 0.08.
  - F955 R930-T4-BASE: P(TOP | small start) < 0.05% in the primary cohort. p = 0.70.
  - F956 R930-T4-LIFT: lookalike lift >= 2 in the primary cohort. p = 0.55.
  - F957 R930-T1-L6: at least 5 of the top 100 pass Benjamini-Hochberg at q = 0.10. p = 0.30.

## Evidence lineage and admission
- Canonical method ids: M1330 (T1 persistence against a matched control), M1331 (T2 cloning against a rule library
  with markouts), M1332 (T3 retail reproducibility of clones and mirrors), M1333 (T4 small-to-top base rate with a
  lookalike control). Parents: M065 (not edited), M127, M129, M166.
- Parent rounds: R450, R205, R211 (NULL), R560 and R561 (pending, other session, post-cut data not opened).
- Samples already seen: REV-DATA built the formation frame, the 960-account sample and fills from formation rows;
  REV-DATA's only touch of evaluation files was a row count per 40-account batch over the whole 2023-2026 history.
  This step read formation and pre rows only. Fresh sample: the whole evaluation window, never summarised.
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This lane is a
  description and persistence test, not a money gate: met: 80%-power calculation, a dependent null (week-block
  bootstrap), a strict clock (windows and the cut fixed before the read); not applicable: leave-two-coins-out (the units
  are accounts; L10 drops the 5 strongest instead); no across-family selection control, so any T2-T4 pattern stays
  exploratory. This file authorizes no reserved read and no order.

## Read procedure
- REV-READ writes `scripts/run_x_revtop.py` and a new module `lab/revtop_clone.py` (T2/T3) with known-answer tests,
  tested on formation rows and synthetic data only. The runner calls `lab.prereg.verify` on this file first, checks
  the sha256 table above, refuses if `experiments/x_revtop_v1/results/.read_started` exists, then creates it and runs
  T1, T4, T2 and T3 once, writing `results/` (json and csv) and printing the T1 verdict.
- Command: `cd /projects/sandbox/wt-reverse && OMP_NUM_THREADS=1 .venv/bin/python scripts/run_x_revtop.py read`.
- T1 and T4 use `lab/revtop.py` as frozen. A bug found in it is fixed in a new versioned module with an impact note;
  if the verdict could flip, the rerun is a new lane.
- At the read, append R930 (one row, trials 1,352 unless fewer variants ran, which the notes say) and M1330-M1333.

## Stop rules
- One read. No new score, group size, control rule, outcome, window, rule, threshold or cost after the read starts;
  anything else is post hoc and labelled so in FINDINGS.
- If the market config or prices cannot be fetched, T2 and T3 report what ran and T1 and T4 still decide and label.
- A T1 NULL is recorded with the same care as a PASS. No real order, key or money.
