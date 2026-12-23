# PREREG: hd_hedgedemand_v1 (does insider unlock supply predict Kraken's perp discount?)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R862
- **Owner (single writer):** Kiro unit HEDGEDEMAND (edge campaign wave 5), branch kiro/w5-hedgedemand
- **Date registered (UTC):** 2026-12-23

## Question
Do holders of locked or vesting supply (teams, investors, foundations) pay Kraken's perp longs by hedging with
Kraken shorts? If so, the coin's upcoming insider unlock supply predicts its Kraken discount across coins and over
time (2026-01-01..2026-09-30), the discount deepens before large insider cliffs and recovers after, and the 2026
compression of Kraken's part of the Kraken-HL gap follows the calendar. Gate 0: a descriptive screen on seen data
(docs/GATES.md), labelled exploratory. Mechanism sources: docs/reviews/kraken_who_pays_20261222.md (a few large
shorts pay), docs/reviews/method_atlas_econ_20261222.md (a premium exists when someone must trade).

## Universe
- The 109 Kraken PF_ perps of `data/kraken_analytics_20261222/universe.csv` (assets on Hyperliquid's main dex,
  listings as of 2026-12-21: current survivors only, so every cross-sectional result is diagnostic).
- Kept: coins whose base ticker (PF_<T>USD, XBT read as BTC) equals a DefiLlama emissions token's index ticker
  (`tokenPrice[0].symbol`, as `scripts/unlock_events.py::index_rows`), with Kraken's 2026-09-30 close over the
  index price in [1/3, 3] (ticker-collision check). Several schedules on one ticker: the one whose ratio is nearest 1.
  Coins without a schedule (mined coins, missing tokens) are excluded, not set to zero. Counts are reported.

## Data (rows before 2026-10-01 only; Kraken and HL rows from 2026-10-01 are reserved by R569, R509 and others)
- Funding, positioning, prices: `scripts/kraken_who_pays.py::build_panel` unchanged (data/allvenue_funding Kraken and
  Hyperliquid hourly rows, pyarrow filter t < 2026-10-01; data/kraken_analytics_20261222 daily buckets; Kraken bars).
- Unlock calendar: DefiLlama emissions snapshot fetched 2026-12-23 by `scripts/fetch_unlocks.py` (unchanged) into
  `data/hedge_demand_20261223/unlocks/2026-12-23/` (manifest with sha256; provenance
  `docs/provenance/hedge_demand_20261223.json`). Latest vintage, revised after the fact: not point-in-time.
- Venue counts: contracts.csv and parquet row-group t statistics of 14 perp venues in data/allvenue_funding.

## Variables (coin c, UTC day t; weeks are ISO weeks, Monday start, the first one 2026-01-01..04)
- U_k(c,t): DefiLlama `documentedData` cumulative unlocked tokens of the sections in class k, at the last point with
  timestamp <= t (0 before a section starts; its last value after it ends). Classes by DefiLlama `categories`:
  **insider** = insiders + privateSale; **treasury** = noncirculating; **community** = publicSale, airdrop, farming,
  staking, liquidity; other = uncategorised sections. circ(c,t) = sum of all sections' U.
- fwd_k_H(c,t) = 100 (U_k(t+H) - U_k(t)) / circ(t), % of circulating supply unlocking in (t, t+H], H = 30, 60, 90.
  usd_k_H = (U_k(t+H) - U_k(t)) x Kraken close of t-1. rec_k_30 = 100 (U_k(t) - U_k(t-30)) / circ(t-30).
- Outcomes: k_long_bp (Kraken funding paid to longs, bp/day of notional, the discount), gap_bp = k_long_bp +
  hl_short_bp (KRAKENWHY's definitions), Kraken share of the gap = sum k_long_bp / sum gap_bp over the cell when
  sum gap_bp > 0, else missing.
- Positioning: top_net (top-20% accounts' (short - long)/(short + long)), net_short, avg short size
  oi_usd / short accounts (= avg long size x long/short accounts, as long OI = short OI).
- Controls: log market cap (circ x close), log Kraken USD volume, vol30 (sd of daily Kraken log returns over t-30..t-1,
  >= 10 days), HL premium hl_prem_bp8, log1p listing age (days), n_venues (perp venues with a contract on the asset
  and a funding row in the week).
- Coin-week cell: means of daily values with >= 4 funding days; unlock variables at the cell's first day.

## Tests (all fixed here)
- **T1 primary, cross-section.** Weekly Fama-MacBeth: k_long_bp on z-scored (within week) log1p(fwd_insider_90),
  log mcap, log volume, vol30, hl_prem_bp8, log age, n_venues, with an intercept; weeks with >= 15 coins. Slope in
  bp/day per cross-sectional sd, and per log1p-% unit (slope / mean weekly sd). Inference: Newey-West t (Bartlett,
  lag 13 weeks, the 90-day overlap) on the weekly slopes; plain FM t reported. **H1 SUPPORTED** when slope > 0, NW t
  >= 2.0; **REVERSED** when slope < 0, NW t <= -2.0; else NOT SUPPORTED.
  Secondaries (decide nothing): H = 30, 60; raw % instead of log1p; log1p(usd_insider_90); y = gap_bp; y = Kraken
  share; treasury and community classes; rec_insider_30; primary spec plus top_net and log avg short size.
- **T2 time series, event study.** Events: R179's rule (`scripts/unlock_events.py::cliff_days`): insiders +
  privateSale cliff allocations summed per UTC day >= 1% of max supply, 14 days apart per coin; every event whose
  [D-60, D+30] meets the sample. Daily coin panel of kept coins: k_long_bp on 1[tau in -60..-1] and 1[tau in 0..+30]
  (tau = t - D of the nearest event within the window, ties to the upcoming one), coin and day fixed effects
  (alternating projections), covariance clustered two-way by coin and ISO week (Cameron-Gelbach-Miller). **H2
  SUPPORTED** when beta_pre > 0 with t >= 2.0, beta_post - beta_pre < 0 with t <= -1.645, and both placebo p <= 0.05;
  REVERSED when beta_pre < 0 with t <= -2.0; else NOT SUPPORTED. Placebos (B = 200 each, seed 20261223), real
  events replaced: P1 same coin, date uniform over the coin's sample days more than 90 days from its real events;
  P2 same date, a random kept coin with no real event within 90 days. p = (1 + #{placebo beta_pre >= beta_pre}) /
  (B + 1). Reported, deciding nothing: 15-day bins -60..+30; T2b, the daily fwd_insider_90 (log1p) with coin and day
  fixed effects, two-way clustered.
- **T3 compression.** Held proxy = KRAKENWHY `held_flags` (top 20 by trailing 14-day mean gap > 1.37 bp/day).
  Predicted change of the held coins' mean k_long_bp from January to September 2026 = T1 slope per unit x change of
  the held coins' mean log1p(fwd_insider_90) (schedule coins only, coverage reported); the same with T2b's slope.
  **EXPLAINS** when the T1 prediction is >= 50% of the actual change and its CI90 excludes 0; else DOES NOT EXPLAIN.
  Also: the cross-coin sd of coin-month k_long against the sd of the fitted unlock term, by month.
- **T4 concentration.** T2's design with log avg short size and top_net as outcomes. **H4 SUPPORTED** when beta_pre >
  0 with t >= 2.0 for log avg short size; top_net reported.
- **Power.** MDE at 80% power, one-sided 5% = `lab.power.mde(SE, 1)` for T1 and T2's primary coefficients; CI90 and
  CI95 for every primary effect, in bp/day.

## Splits and cost
No split: one seen window, 2026-01-01..09-30 (about 39 weeks), all of it seen for other questions, never for this
one. No trading rule is scored here, so no cost; any filter proposed afterwards states costs at 1x/2x/3x.

## Null and verdict
Registry verdict: PARTIAL when H1 and H2 are both SUPPORTED (an in-sample screen only), else NULL. A null narrows
"who pays" and is written with the same care.

## Multiplicity
17 trials: T1 primary + 10 secondaries, T2 beta_pre, beta_post and T2b, T3, T4 two outcomes. Program trials before
this lane: 9,786,592 (`registry.program_trials`). A t of 2 to 3 here does not survive the program's multiplicity.

## Forecast (outside view, written before the freeze)
- KRAKENWHY rejected the many-hedgers reading (more long accounts on discount coins, 8-9 of 9 months) but left "a few
  large shorts" open; R265/R181 found insider cliffs move prices (spot sellers), which says nothing about Kraken
  hedges. A regulated-venue hedge of locked tokens is plausible but would be one channel among many. Prior pi = 0.15.
- Power at about 39 weeks and about 100 kept events: unknown before the run; guessed 0.5.
- P(PASS) = 0.15 x 0.5 + 0.85 x 0.05 = 0.12 (F400). Worth it: cheap, and a payer no one has tested.
