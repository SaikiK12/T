# PREREG: hl_winners_v1, what the accounts that make money on Hyperliquid hold and do (WIN1), a description

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R560
- **Owner (single writer):** Claude (session claude/yo-9a1k5w)
- **Date registered (UTC):** 2026-12-16
- **Question row:** WIN1 in `docs/reviews/open_questions.md`. Owner, 2026-12-16: "les gens qui font du pnl de 1k
  etc c'est quoi leurs meilleures stratégies", then "analyse les meilleurs comptes pumpfun hyperliquid etc".
- **Label: a description on partly seen data, not a test of money.** No strategy is traded, and no yield comes out of
  it. Seen before this file:
  - the pilot's numbers on the 11-06 leaderboard and its 10-19 / 11-03 week persistence
    (`docs/reviews/room_20261215/hl_winners_pilot.md`);
  - the first rows of `positions/2026-10-19.csv.gz` (one account short BTC and ETH);
  - counts only: 2,681 accounts with equity ≥ 1 M$ on 10-19, of which 2,557 are in the 11-06 snapshot; 79 picks on
    11-06, 63 of them with an open position at 01:00; the first hour of each day file used below is a snapshot, and
    `positionValue` is never negative (unsigned, the sign is szi's).
  - No outcome by class, no funding total, no book statistic.

## What the lab already knows
- **C04** (`docs/archive/CLAIMS.md:19`): "On-chain top traders keep winning, and mirroring them pays", grade C,
  "persistence untested". Its warning: "big PnL comes from a few levered directional bets… in a trend,
  'persistence' is beta".
- **M065** (`registry/methods.csv:66`): BLOCKED, "Needs ~30 days of snapshots". The lab holds 9 snapshot days over
  18 days (10-19 to 11-06). This round does not test the mirror, only the description and a 17.6-day persistence.
- **C20** (`docs/archive/CLAIMS.md:35`): "almost everyone who day-trades loses; persistent winners are under 1%".
- **The pilot** (above): the highest-turnover fifth lost, but 96% of it entered through the volume filter; the
  middle fifth made 61% of gross positive PnL, two accounts most of its net.
- **pump.fun** (arXiv 2610.39458, read 12-16; outside this round): coordinated groups and creators win, copying the
  earliest group signal loses out of sample in 32 of 32 configurations.

## Mechanism (assumed; what can pay an account on a perp venue)
1. The mark-to-market of positions it holds (direction, leverage).
2. Trading within the hour: spread capture and maker rebates, net of taker fees.
3. Funding received or paid on held positions (hourly on Hyperliquid).
4. Things this round cannot see: spot, builder-deployed HIP-3 dexes, the other leg of a hedge on another venue,
   other addresses of the same owner.

The record of the data is the collector's docstring (`scripts/scrape_hyperliquid.py:1-45`). The first hour of each
day file is a snapshot of every open main-dex position of every account read, with exact sizes. A leaderboard row
aggregates the master and its sub-accounts (`:21-22`); sub-account positions are read under the pick (`account`).

## Data (sha256 pinned; the runner refuses on a mismatch)
| file | sha256 |
|---|---|
| experiments/copylead_data/hyperliquid/leaderboard/2026-10-19.csv.gz | f55488439629d9fde0156a245e704adefbedad9613196fa1272ecb954ae2dfbf |
| experiments/copylead_data/hyperliquid/leaderboard/2026-11-06.csv.gz | a57eceb9a0055802ed54ab52e4a1164ae93b71b3dd9438c2ac52c5313e010788 |
| experiments/copylead_data/hyperliquid/picks/2026-11-06.csv | 67a31758288545b468b1858f31219c861f13440a3f2363b9c5684bbdb772a67c |
| experiments/copylead_data/hyperliquid/positions/2026-10-19.csv.gz | 56da24ed4b66aaae5ac6c946540439c8e2317518db2030ad8ebb513af11743a6 |
| experiments/copylead_data/hyperliquid/positions/2026-10-22.csv.gz | 7d41ea7789a9dde5dffd4f48c1cda840d37b825b9be7ec094dbd0698a15be0c5 |
| experiments/copylead_data/hyperliquid/positions/2026-11-03.csv.gz | a77d829a38e0b0b2121c1eb91c25039223ffcc9e188c22a2570d1f224ed40f82 |
| experiments/copylead_data/hyperliquid/positions/2026-11-06.csv.gz | 26de7aa677a7b3ce479f784e09ffc129dfabecb5acb2e756d18aa16ced2424bf |
| experiments/copylead_data/hyperliquid/accounts/2026-10-19.csv.gz | d8be87077fb19820930034be96aab0a701c7f5526d6bea21cd747905ec6ecb72 |
| experiments/copylead_data/hyperliquid/accounts/2026-10-22.csv.gz | 9621f19ad3ae5becf40b14b134554190f5b64756ad34d8223092b20ea4ba21df |
| experiments/copylead_data/hyperliquid/accounts/2026-11-03.csv.gz | beece6cbb074bb067a85250ab0c1a3f7ec5c8b9d5602804d452869c91b8a2d47 |
| experiments/copylead_data/hyperliquid/accounts/2026-11-06.csv.gz | 4378d1553ab1524060dbabe44ab8c98bc9575fe0db635b2536ac0bb2af1b5f6c |
| experiments/hl_winners_v1/inputs/user_funding.csv.gz | 088686f5f9e82c356a60d5e9dbeb0b11e0437a3356dc03e1a6d4f2d675573fb9 |
| experiments/hl_winners_v1/fetch_funding.py | a3b76b5cc879b24c3dcb4047b2c3bbdf2c541d66f1feda03c227a7832f6d7c6e |
| experiments/hl_winners_v1/run.py | 75ae99ac83ddf03e23b54fe7131ffa26dc2cf9fbfe8ac590b2e472a5905941cb |

- The nine leaderboard snapshots (10-19, 20, 21, 22, 26, 11-03, 04, 05, 06) are read for B5 only; their sha256 are
  printed by the runner and kept in `results/run.log`.
- `inputs/user_funding.csv.gz` comes from `experiments/hl_winners_v1/fetch_funding.py`: public `userFunding` for
  every account read under an 11-06 pick (the pick and its sub-accounts in `accounts/2026-11-06.csv.gz`), window
  2026-10-07 00:00Z to 2026-11-06 01:30Z. It asserts every row is inside the window, which ends before the
  2026-11-18 seal. Before the freeze only its counts were printed: 347 accounts, 670 calls, 183,092 rows after removing the
  repeats of the at-timestamp restart, 285 accounts with rows.
- The books, equity and the leaderboard use 11-06 at 01:00 (01:30 for the leaderboard). The one exception is the
  funding account list: `fetch_funding.py` took it from every hour of `accounts/2026-11-06.csv.gz` (01:00, 10:00,
  14:00), so a sub-account first read at 10:00 or 14:00 is included (critic item 2). Nothing after 2026-11-06 14:00Z
  is read, and all of it is before the 11-18 seal.
- `usdc` is positive when received. This was checked on the 12-16 probe row: a short BNB position (szi −1182.3) with
  fundingRate +8.4e-6, where longs pay shorts, shows usdc +183.9.

## Part A: style before, outcome after (every account with equity ≥ 1 M$ on 10-19)
- **Population:** rows of the 10-19 snapshot with `accountValue` ≥ 1e6. The entry is set by equity before the
  outcome window, not by volume or the result.
- **Style (measured on 10-19, before the outcome):** turnover T = month_vlm / accountValue. Classes: idle (T = 0),
  T < 1, 1 ≤ T < 10, 10 ≤ T < 100, T ≥ 100.
- **Outcome:** ΔPnL = allTime_pnl(11-06) − allTime_pnl(10-19), about 17.6 days (10-19 10:38Z to 11-06 00:56Z by
  `source_modified_utc`). ROI = ΔPnL / accountValue(10-19). An account absent from the 11-06 snapshot has no outcome
  and is counted as missing, by class. The 11-06 filter drops accounts that fell under all three of its bars, so
  missing tracks losses (critic item 3). Every win share is reported twice: among found accounts, and with missing
  counted as a loss (`share_win_lb`).
- **Per class:** n, n missing, share ΔPnL > 0 and share ΔPnL = 0 among those found, Σ ΔPnL, median, mean, 10th and
  90th percentile of ROI, and the share of the population's Σ of positive ΔPnL.
- **Persistence:** among accounts found and not idle, the Spearman correlation between month_pnl(10-19) /
  accountValue(10-19) (a window that ends where the outcome starts) and ROI; P(ROI > 0 | month_pnl(10-19) > 0)
  against P(ROI > 0 | month_pnl(10-19) < 0). Overall and per class, the win shares also with missing counted as a
  loss.
- **Sanity:** among idle accounts with month_vlm = 0 on both dates, the share with ΔPnL exactly 0 and the share with
  |ROI| > 1% (an idle account can still hold positions that move). If the latter is above 0.10, the runner prints
  "PART A UNRELIABLE" and the FINDINGS reports Part A as unreliable.
- **The market:** BTC's mark at 10-19 10:00 and 11-06 01:00, each the median of positionValue / |szi| over the BTC
  rows of that snapshot hour.

## Part B: the 79 picks of 11-06 (top 50 by month PnL ∪ top 50 by allTime, equity ≥ 1 M$, month volume ≥ 10 M$)
Each pick is aggregated over itself and its sub-accounts (all rows whose `address` is the pick).
- **B1, the book at 11-06 01:00** (snapshot hour). Per coin c, the net notional N_c = Σ sign(szi) × positionValue and
  the net size S_c = Σ szi, over the pick's accounts. Gross G = Σ_c |N_c|; net share = Σ_c N_c / G; coins = number of c
  with S_c ≠ 0; top-coin share = max_c |N_c| / G; BTC+ETH share = (|N_BTC| + |N_ETH|) / G; unrealized U = Σ
  unrealizedPnl over the pick's rows. Equity E = Σ accountValue over the pick's rows in `accounts/2026-11-06` at
  01:00; gross leverage = G / E. A pick with no open position has G = 0 and is "flat" (shares undefined).
- **B2, funding:** F = Σ usdc of the pick's rows in `user_funding` (positive = received). Reported: F, F / month_pnl
  for picks with month_pnl > 0, and Σ F against Σ positive month_pnl. F is split into the main dex and the
  builder-deployed dexes (coin names with ':'), since B1 reads the main dex only.
- **B3, a fee band** (page `hyperliquid.gitbook.io/hyperliquid-docs/trading/fees`, read in the browser on
  2026-12-16: perps tier 0 "0.045%" taker and "0.015%" maker; tier 6 (">7B" of 14-day volume) "0.024%" and
  "0.000%"; maker rebates "-0.001%", "-0.002%" and "-0.003%" above 0.5%, 1.5% and 3.0% of maker volume;
  "Sub-account volume counts toward the master account"): fee_high = 0.00045 ×
  month_vlm (all taker at the base tier), fee_low = −0.00003 × month_vlm (all maker at the best rebate). Reported
  against |month_pnl|. Volume may count both sides and large accounts pay less than the base tier, so fee_high is
  an upper bound.
- **B4, how long the book is held.** Books at the first (snapshot) hour of 10-19, 10-22, 11-03 and 11-06. A pick is
  present at a date when its address is in that day's `accounts` file at that hour. For a pick present at both dates
  of a pair (d1, d2), a coin it no longer holds at d2 has S_c(d2) = 0: kept = Σ_c min(|S_c(d1)|, |S_c(d2)|) × 1[same sign] × px_c(d1) / Σ_c
  |S_c(d1)| × px_c(d1), with px_c(d1) = Σ positionValue / Σ |szi| over the pick's c rows at d1. Pairs: 10-19→10-22
  (2.67 days, 10:00 to 02:00), 11-03→11-06 (2.1 days), 10-19→11-06 (17.6 days). Picks flat at d1 are left out of that pair.
- **B5, day hit rate:** per pick, over the nine snapshots, the share of day_pnl > 0 among day_pnl ≠ 0. Some day
  windows overlap (11-03 21:42, 11-04 08:43 and 11-05 00:45 are less than 24 h apart), so it is descriptive only. The picks were chosen by
  their PnL, so this is the hit rate of selected winners, not of a style.
- **B6, classes** (fixed now): the Part A turnover classes on 11-06 (month_vlm / accountValue of the 11-06 row), and
  a flag "maker-like" = T ≥ 100 and |net share| ≤ 0.25. Per class and for the flag: n, Σ month_pnl, its share of the
  picks' Σ positive month_pnl, and the medians of gross leverage, net share, coins, top-coin share, BTC+ETH share,
  F / month_pnl, U / month_pnl, kept 10-19→11-06, and day hit rate. A flat pick has no net share, so it is never
  maker-like. The flat picks with T ≥ 100 are counted with their Σ month_pnl beside the flag (critic item 6).
- **B7, totals over the picks:** Σ month_pnl, Σ positive month_pnl, Σ F, Σ U, the fee band, and the 5 largest month
  PnLs with their class, gross leverage, net share, top coin and its sign (addresses shortened to 6 characters).
- **Cross-checks, reported:** E against the 11-06 leaderboard accountValue of the pick (ratio median and range);
  picks with month_pnl > 0 but G = 0.

## How the numbers will be read (written before the run)
- **"Mostly directional holders"** if picks with T < 10 carry more than half the picks' Σ positive month_pnl AND
  their median kept 10-19→11-06 is at least 0.5.
- **"Mostly market makers"** if the maker-like flag carries more than half of it. An upper version adds the flat
  T ≥ 100 picks.
- **"Funding is a main source"** if Σ F is more than 20% of Σ positive month_pnl over picks with month_pnl > 0.
- **"Winners persist beyond chance"** (Part A, the "all" row) if the Spearman is ≥ 0.2 and P(win | won) − P(win | lost) ≥ 0.15.
  Even then the shared market direction is not removed (positions of non-picks are not held), so it reads "persist,
  common direction not excluded". The gap is also shown with missing counted as a loss.
- **F183** resolves on the found shares, and is reported again on `share_win_lb`.
- Otherwise the reading is "mixed", with the class shares as measured.

## Forecasts (into `registry/forecasts.csv` the same hour)
| id | event | p | why |
|---|---|---|---|
| F180 | picks with T < 10 carry > 50% of the picks' Σ positive month_pnl | 0.60 | C04's warning and the pilot's middle fifth |
| F181 | Σ F > 20% of Σ positive month_pnl (picks with month_pnl > 0) | 0.15 | funding is small against directional moves in a month |
| F182 | Part A Spearman ≥ 0.2 and P(win\|won) − P(win\|lost) ≥ 0.15 | 0.40 | the pilot's week read (0.35 and 0.27) is partly the market's direction |
| F183 | among the four non-idle classes of Part A, T ≥ 100 has the highest share of ROI > 0 | 0.35 | market makers would win often; under an equity filter the high-turnover small accounts are mostly gone |

## Pre-mortem (it misled because…)
1. allTime_pnl differences are not PnL (a reset, or transfers counted). The idle sanity line shows it; if more than
   10% of idle accounts move by more than 1% of equity, Part A is reported as unreliable.
2. The leaderboard's equity counts sub-accounts but not spot; gross leverage is then off. The E cross-check shows it.
3. A winner hedges on another venue, so it looks directional here. Not visible; named in the FINDINGS.
4. A market maker spreads its volume over many unrelated addresses, so its turnover looks low. Not visible.
5. 17.6 days is one regime: the outcome is mostly the market's direction in those days. The BTC line shows the
   regime; persistence is not read as skill.

## Blind zone
- It cannot see spot, HIP-3, other venues, other addresses, or fees actually paid.
- It cannot say whether copying pays (C04 part B, a forward collection after the seal lifts).
- Part B is chosen by the result (top by month or allTime PnL); only Part A has an entry set before the outcome.

## Runner
`experiments/hl_winners_v1/run.py` (sha256 above): verifies this file and every input hash, computes Parts A and B,
writes `results/part_a.csv`, `results/part_b_picks.csv`, `results/part_b_classes.csv`, `results/run.log`. A
self-check recomputes one pick's gross, net share and funding by a second route and stops on a mismatch.
