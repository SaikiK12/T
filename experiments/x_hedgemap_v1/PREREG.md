# PREREG: x_hedgemap_v1, the hedge-venue map out of time and a fixed-direction carry on Kraken-staked coins

Freeze with `lab.prereg.freeze()` before any funding statistic on 2023-06..2025-11. After that this file is never
edited.

- **Registry id:** R868
- **Owner (single writer):** Kiro unit HEDGEMAP, branch `kiro/w12-hedgemap`
- **Date registered (UTC):** 2026-12-23

Method rows: M1262 (K26, updated by this lane), M1272 (T1b venue-relative map), M1273 (T2 fixed-direction carry),
M1274 (T1c on-chain proof-of-stake proxy). Forecasts F498-F499 (resolve rows F392-F393). Seen data only (rows before
2026-10-01, filtered at read time); no reserved sample is read.

## Question
Do perp funding rates on coins that Kraken stakes sit below those of unstaked coins on Hyperliquid out of time
(2023-06..2025-11), and is Hyperliquid the venue where that depression is largest? Does a fixed long-HL / short-X
book on those coins beat R275's trailing-mean direction on the same coins and days?

Origin: R872 T3 (HL funding on Kraken-staked coins 2.26 bp/day below unstaked coins, 2026-01..09) and R893 (Kraken
+2.65 bp/day above HL on staked coins). MENDELEEV2's K26 reading: stakers hedge on HL.

## What was seen before this freeze (disclosed)
- Power (`power.json`): out-of-time availability only (`asset`, `symbol`, `hour` columns; no rate column read) and
  dispersion from 2026-01..09 (in-sample, already read by R872/R893).
- The T2 power universes (warm-up from 2025-12-01) loaded each per-symbol funding/bar file's rows before 2026-10-01
  into memory; the engine discarded the rows before 2025-12-01 before any computation. No out-of-time value was
  computed or printed. From then on every read has a lower bound (t >= t0 - 7 days) and the upper cut in the filter.
- A crash-test (`run_x_hedgemap.py dry`) ran every code path on 2026 rows only (2026-01..04 and 2026-05..09). It
  showed the raw staked-minus-unstaked offset negative on most CEX venues in 2026 (Binance -5.5, Gate -6.9, OKX -6.9,
  HL -3.1 bp/day in 2026-01..04), and the venue-relative version (T1b) near zero on HL (-0.23, t -1.4; then +0.24).
  So the raw offset may be a composition effect common to every venue (Kraken stakes large caps; the unstaked median
  is a small cap). T1b was written into the runner before the dry run; its role as the specificity test below is
  fixed here, after the dry run and before any out-of-time read.
- Kraken perp funding before 2025-12-17 is not held (the API serves the last year; BLOCK on the board, 14:22Z). So
  the briefed Kraken leg cannot run out of time; T2 decides on Binance (see T2).

## Universe and treatment
- **Kraken-staked (K):** a coin is staked in month m if Kraken's staking page lists it as staked in the latest Wayback
  capture dated before m's first day. 2023-01..2025-09 captures: `data/hedge_map_20261223` (23 parsed, 2 without
  `__NEXT_DATA__` skipped), CMS records with `field_staking_type` "On-chain"; 2025-10..12 captures: STAKEHEDGE's
  `staking_snapshots.csv` (`staking_type` staking); 2026-01..09: STAKEHEDGE's `staking_table.csv` (R872 T3's table).
  Shortcode -> asset `<code>USDT`, ETH2 -> ETH, MATIC -> MATICUSDT and POLUSDT. 16-22 coins a month out of time
  (`treatment.csv`). Seam check 2025-09-01 (CMS) vs 2025-10-05 (Earn state): 20 coins in both, BTC and BNB added.
- **On-chain proxy (P, T1c):** the fixed list `POS` in `scripts/run_x_hedgemap.py` (53 native proof-of-stake
  tokens with protocol staking rewards; STRK from 2024-12, HYPE and S from 2025-01, POL from 2024-10, BABY from
  2025-05). Binary; no yield series was collected for P (not done: DefiLlama or dated docs yields).
- Survivorship: venue listings as held in `allvenue_funding` (delisted contracts may be missing).

## Data
- `data/allvenue_funding/panel_funding_hourly.parquet` (provenance `docs/provenance/allvenue_funding.json` sha256
  8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb): filters at read time hour in
  [2023-06-01, 2026-10-01), venue = v, guard in {pass, ref}; Hyperliquid main dex only; one symbol per asset
  (most rows); f = 1e4 x sum of the day's `rate_per_hour` (bp/day paid by longs), days with >= 20 rows; 2025-12 rows
  are dropped (neither window).
- T2: `data/allvenue_funding/<venue>/bars|funding/<symbol>.parquet`, filters t in [2023-03-25, 2026-10-01).
- Hashed inputs (sha256):
  - `scripts/run_x_hedgemap.py` f067a0207382dfb85cfecdb74960ae9fa9f942909b1a385e4a96b1b398010464
  - `scripts/run_x_dynscreen.py` 2ea42b811e3967b693aa4eb3d1fcb2a0e1c6347dfabb1582e7a3c96b7878966d
  - `lab/xfund_v3.py` 8394f03d49bcb439c7f723029622c1021a8088819347dd00f90f2e8085ae1624
  - `lab/xfund_v2.py` fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd
  - `lab/xfund.py` d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d
  - `lab/events.py` c0c72c0935d92c33b74f25b22fe52e5a8ce6867d54161349eb4311be0d6e3489
  - `experiments/x_hedgemap_v1/treatment.csv` 8bc5e8b0cccd851df6b13e0d2b03bb27976de90107c88fa2c884b14115d73039
  - `experiments/x_hedgemap_v1/power.json` 2a6437dcb50330662d61937266a40a86b582cc331fee7c7c145e14d1e5177f89
  - `data/hedge_map_20261223/staking_snapshots_2023_2025.csv` 89ff32bb07a47597f1a5eb47448e1bfc6c6fe12478d641b9a0c757c38dabb5c9
  - `data/stake_hedge_20261223/staking_snapshots.csv` bceffc33a04685e96b221ad5532366d0ecdfc118313b5413b91913714b5a368a
  - `data/stake_hedge_20261223/staking_table.csv` f212512c736825fb12dc63128832922438c3d9d1e11ab40c612c3339bce3c86e
  - `docs/provenance/hedge_map_20261223.json` 58b0398babe81a65287ccea832431d5c2dc2988ecd47a12dbc1ebcf6f300055f
  - `experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv` 152ee67f379ad4c18096645399fb4c936a4ae93770faec0d522bf8bfa2bed772

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, units | Window and close rule | Available by decision time? | Membership vintage | Missing-value rule |
|---|---|---|---|---|---|---|
| staked_K(i, m) | Kraken staking page captures | Wayback of kraken.com | latest capture before m-01 | yes (capture precedes month) | point-in-time captures; venue listings current-survivor | month without a prior capture: not in sample |
| f(v, i, d) bp/day | rate_per_hour | allvenue_funding panel | UTC day, >= 20 hourly rows | outcome, not a decision input | as held | day dropped |
| O(v, d) | f, staked_K | derived | staked mean - unstaked median, >= 3 staked, >= 10 unstaked | outcome | as above | day dropped |
| FIX / R275 entries | 14-day funding windows, closes, 30-day return corr | lab.xfund_v3 | day d, data <= d | yes (causal engine) | as held | v3 stale/identity rules |

## Tests and decisions (closed list)
Inference: daily series, mean and month-clustered t (`lab.events.clustered_t`, cluster = calendar month); T_MIN 2.0.
Out of time = days 2023-06-01..2025-11-30 (OOS); in-sample = 2026-01-01..2026-09-30 (shown apart, never decides).

- **T1 (decisive, M1262).** Per venue v: O(v, d). Ranking of venues with >= 6 OOS months by mean OOS offset.
  - Decision on HL: `REPLICATED` if mean < 0 and t <= -2; `WRONG_SIGN` if mean > 0 and t >= 2; else
    `NOT_REPLICATED`. Also reported: whether HL ranks most negative.
- **T1b (label, M1272, specificity).** Same with each f replaced by f minus the coin's same-day median over venues
  (coins on >= 3 venues that day; >= 3 staked and >= 3 unstaked coins). `HL_SPECIFIC` if HL's OOS mean < 0 and
  t <= -2. The reading "hedgers hedge on HL" needs T1 REPLICATED **and** T1b HL_SPECIFIC; T1 without T1b is a
  composition effect common to venues.
- **T1c (label, M1274).** T1 with the on-chain proxy P in place of K (reported per venue).
- **T1d (label).** Per venue, OOS staked coin-month offsets (f minus the same-day unstaked median) on Kraken's posted
  flexible rate (mid of the range, bp/day), OLS with month-clustered SE (reported; R872's 2026 slope -0.69).
- **T2 (money, M1273).** Pair X + Hyperliquid on the coins staked in the day's month and listed on both.
  - FIX: long HL / short X on every eligible coin (`u.candidate` non-empty: both legs fresh, 14-day windows, 30-day
    return correlation >= 0.9), up to K 20 in table order; exits: v3 forced exits and `unstaked`; no spread exit.
  - R275: lab.xfund_v3 Book (14 d, 5%/yr entry, half that exit, K 20), entries limited to staked coins, `unstaked`
    exit.
  - Accounting: lab.xfund_v3 replay from 2023-06-01; net = (gross - c x legs) / (2 K), c = 7/14/21 bp per leg side
    (1x/2x/3x, R630's COSTS; 2x is close to the measured Kraken 18 / HL 7.6 average). Also per deployed capital
    (2 x held pairs).
  - Decision (X = Binance): `PASS0` if FIX - R275 at 2x > 0 with t >= 2 and FIX's own 2x net per deployed capital
    > the mean 3-month T-bill (DTB3) over the same days; `HARM0` if t <= -2; else `NULL0`. OKX and Gate: the same
    rule, reported as labels. Kraken + HL: 2026 only (in-sample), since Kraken funding starts 2025-12-17 here.
  - M1262's falsifier: FIX's own net at 2x <= 0 (per deployed capital) on Binance OOS.
- **T3 (descriptive).** O(v, d) and T1b by half-year (2023H2..2025H2, 2026H1/H2 in-sample); the hedge venue of a
  half-year is the most negative venue. No decision.

Trials: T1, T1b, T1c, T1d on the 8 venues with >= 6 OOS months per power.json (binance, deribit, dydx, gate,
hyperliquid, kucoin, lighter, okx) = 32; T2 three pairs at 2x = 3; total **35**. Read against
`registry.program_trials()`.

## Power (power.json)
- T1 HL: 30 OOS months, sd of 2026 month means 1.28 bp/day -> MDE80 0.58 bp/day (one-sided 5%) against the 2026
  effect 2.26. Binance 0.85, dYdX 0.72, Gate 1.27, KuCoin 1.49, OKX 1.83, Lighter 0.80 (11 months), Deribit 0.41
  (15 months). Kraken, Bitfinex, Bitget: no OOS rows; MEXC 5 months (reported, not ranked).
- T2: sd of 2026 month means of FIX - R275 at 2x: Binance 0.51 -> MDE80 0.23 bp/day of capital over 30 months; OKX
  0.21, Gate 0.26 (Kraken in-sample 0.19).

## Splits and cost
OOS 2023-06..2025-11 decides; 2026-01..09 in-sample shown apart. Costs 1x/2x/3x = 7/14/21 bp per leg side.
Hurdles: 3-month T-bill (DTB3) and the stake bar 1.52 bp/day reported.

## Not done (limits fixed now)
- No Kraken leg out of time (data not held). No yields for the on-chain proxy. Venue listings are current survivors.
- No Bybit (not in the panel).
