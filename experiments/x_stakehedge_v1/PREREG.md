# PREREG: x_stakehedge_v1, do stakers' hedges set Kraken's funding discount (H-STAKE)?

Freeze with `lab.prereg.freeze()` before running anything that relates funding gaps to staking. After that this file
is never edited.

- **Registry id:** R893
- **Owner (single writer):** Kiro unit STAKEHEDGE, branch `kiro/w8-stakehedge`
- **Date registered (UTC):** 2026-12-23

Method rows: M1190 (P1 dose-response), M1191 (P2 native-yield channel), M1192 (P3 within-coin changes and events),
M1193 (P4 large shorts), M1194 (P5 other venues). Seen data only (rows before 2026-10-01); no reserved sample is read,
pass or fail.

## Question
CARRY_KHL earns a two-direction level gap between Kraken's and Hyperliquid's funding (SIZING,
`docs/reviews/sizing_20261223.md`); KRAKENWHY (`docs/reviews/kraken_who_pays_20261222.md` §4) rejected "many hedgers"
but left "a few large shorts pay" (average short 2.1 x average long on discount coins) untested. H-STAKE: holders who
stake a coin for yield and short its perp to remove price risk accept paying funding up to their staking yield. If
they short on Kraken (Kraken Earn holds the stake; EEA clients are routed to Kraken's UK MTF) and not on Hyperliquid
(no staking product), Kraken-minus-HL funding on stakeable coins sits below that of other coins.

## Units and sign
- D (coin-day) = Kraken minus Hyperliquid funding paid by longs, bp/day of notional = 1e4 x (sum of the day's
  Kraken hourly rates - sum of HL's). D < 0 is a Kraken discount; CARRY_KHL's long-Kraken / short-HL leg earns -D
  (KRAKENWHY's `gap_bp`).
- s = Kraken's posted staking reward, bp/day = APR % x 100 / 365 (1%/yr = 0.274 bp/day). Primary s_best = max(mid
  flexible, mid bonded) of the month's snapshot (the best rate a staker could take); 0 if not listed that month.
- Full pass-through benchmark: dD/ds = -1.

## Power (run before this file was written: `scripts/run_x_stakehedge.py power` -> `power.json`)
- Panel: 107 coins listed on Kraken PF_ and Hyperliquid's main dex with R862 controls, 961 coin-months (>= 15 days),
  9 months 2026-01..09. Kraken lists 18 of them for staking in at least one month (ADA, ATOM, AVAX, BNB, BTC, DOT,
  ETH, HYPE, INJ, MON, NEAR, POL, SEI, SOL, SUI, TAO, TIA, TRX); mean s_best over their months 1.19 bp/day.
- Outcome-only dispersion: cross-coin SD of the coin-mean D 9.85 bp/day, 9.77 after the controls (no staking
  variable); by month 29.8 (Jan) -> 8.4 (Sep), as KRAKENWHY's 29.6 -> 9.0. Regressor-only: SD of the coin-mean s_best
  after the controls 0.63 bp/day. Between-coin share of coin-month variance 0.25; within-coin-and-month residual SD
  16.6 bp/day; 9 coins change their rate by > 0.25 bp/day (SD of changes 0.47).
- **MDE80 (one-sided 5%) of the P1 slope: 3.73 at the coin level** (2.49 x 9.77 / (0.63 x sqrt 107)); 2.23 if
  coin-months were independent (they are not). **Both exceed the full pass-through of 1**: power at a slope of -1 is
  about 0.16 (coin level). **The lane is descriptive** (brief): no PASS is available; P1 is an estimate with a
  confidence interval, read against -1 and 0. The within-coin design (P3) has less power (rate changes of 0.5 bp/day
  against a 16.6 bp/day residual).
- Magnitude bound, fixed now: even at full pass-through, staking can move D by at most s, i.e. about 1.2 bp/day on
  staked coins (max 6.1 for ATOM's bonded rate), against discounts of 10-30 bp/day on discount coins.

## Data (all filtered at read time)
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet`, pyarrow filters `hour >= 1767225600000`
  (2026-01-01), `hour < 1790812800000` (2026-10-01), one venue at a time, `guard == "pass"` (identity guard);
  Hyperliquid main dex only (symbol without ':'); one symbol per venue and asset (most rows). A day's funding = sum of
  its hourly rows (8h venues spread each settlement over its hours), kept when >= 20 rows on both venues. Second
  source: against KRAKENWHY's per-venue-file panel (`data/hedge_demand_20261223/panel_day.csv.gz`), 29,167 coin-days:
  coin-month median |diff| 0.013 bp/day, p99 0.89, correlation 0.99997 (`check_second_source.json`); daily
  differences (median 0.28 bp) come from day boundaries (settlement time vs covered hour).
- Controls (coin-month means, `data/hedge_demand_20261223/panel_day.csv.gz`, KRAKENWHY/R862 build, same cut): log
  Kraken OI in USD, log Kraken volume in USD, log listing age, R862's unlock pressure `x_fwd90` (0 plus a no-data
  dummy where R862 kept no unlock map), Hyperliquid-native dummy (HYPE). Month fixed effects.
- Staking: `data/stake_hedge_20261223/staking_snapshots.csv` (sha256 bceffc33...) from 13 Wayback snapshots of
  `https://www.kraken.com/features/staking` (target of the 308 from `/features/staking-coins` since 2025-04), one per
  month 2025-09..2026-09, parsed from the page's dehydrated `EARN_STRATEGIES_SUBSCRIBER` (to 2026-03) and
  `EARN_STRATEGIES_V2_SUBSCRIBER` (from 2026-04) queries; `staking_table.csv` (sha256 f212512c...) is the month
  table. Crawler countries vary (US, CA, IN, LT); a coin missing in month m but listed in m-1 and m+1 carries m-1's
  rates. Request log with URL, UTC time, status and sha256: `fetch_log.jsonl`.
- P2 native yields: DefiLlama `yields.llama.fi/chart/<pool>` for benqi sAVAX, kinetiq kHYPE, stake.link stLINK, rhea
  rNEAR, points before 2026-10-01 only (`defillama/pools.json`, sha256 b403b97a...). ETH/SOL LSTs belong to YIELDTRI
  and are Kraken-staked coins anyway. Other unstaked chains have no dated public source here: they are left out of P2.
- P4: Kraken analytics account counts by side (same panel_day): log(long accounts / short accounts) =
  log(average short size / average long size), since long OI = short OI on a perp. OI by side is not separable.
- P5: venues binance, okx, bitget, kucoin, gate (integrated staking/Earn products) and dydx, lighter (none), each
  minus Hyperliquid, same filters; Kraken's staking rate is the coin's staking-yield proxy (deviation from the brief:
  each venue's own product list is not fetched). Aster is not in the pool.

## Tests (all on coin-months; coin-clustered CR1 covariance unless stated)
- **P1 (decisive in the brief, descriptive here by power):** pooled OLS of D on s_best + controls + month FE.
  Statistic: slope b, t, one-sided p for b < 0, CI95, t against -1. Randomization check: permute coins' whole
  staking paths across coins (2,000 draws, seed 20261223), one-sided p = share of permuted slopes <= b.
  - Label: **CONSISTENT** if t <= -1.645 and permutation p < 0.05; **REVERSED** if t >= 2.0; else **NULL**.
  - Robustness (non-deciding): flexible rate s_flex; stakeable dummy; no controls; without BTC and ETH;
    Fama-MacBeth over the 9 months (raw units); Kraken's own level and HL's own level as outcomes.
  - P0 magnitude: among discount coin-months (D < -1.37 bp/day, 5%/yr) the mean s_best over the mean discount, and
    the staked share of discount months.
- **P2 (channel, descriptive):** coin-months not staked on Kraken that month with a native LST yield: per coin, mean
  native yield (bp/day) and mean excess D (D minus that month's mean D over unstaked coins without native data). A
  pooled slope on s_native only if >= 8 such coins (not expected). Reading fixed now:
  - P1 CONSISTENT and P2 mean excess D >= -0.5 x mean s_native: **Kraken-product channel**;
  - P1 CONSISTENT and P2 mean excess D < -0.5 x mean s_native: **general staking channel**;
  - P1 not CONSISTENT: **neither** (whatever P2 shows).
- **P3 (within-coin, descriptive):** (a) coin and month FE regression of D on s_best; (b) events in the panel: launch
  (first listing >= 1%/yr), removal, or a change of the best rate by >= 1 point and >= 20%; event day = first day of
  the first month whose snapshot shows the new regime (true date between two snapshots, up to ~5 weeks earlier).
  Window: mean D over days [e, e+60) minus [e-60, e), each side >= 30 days. Predicted sign of the change: launch or
  rate up -> D falls; removal or rate down -> D rises. Placebo: 500 same-coin dates more than 60 days from e; share of
  placebo changes at least as extreme in the predicted direction. Summary: events with the predicted sign (binomial
  one-sided p vs 0.5) and events with placebo share <= 0.10.
- **P4 (large shorts, descriptive):** log(long/short accounts) on a staked dummy + controls + month FE; predicted > 0
  (stakeable coins have larger average shorts relative to longs). Also with D as a control (accounts follow funding,
  KRAKENWHY §2).
- **P5 (other venues, descriptive):** for each venue, venue-minus-HL D on s_best + controls + month FE (skipped below
  20 coins or 10 staked coin-months). H-STAKE predicts b < 0 for Earn venues and b = 0 for dydx/lighter.

## Null
- P1: b = 0 (cluster t, normal) and the coin-permutation distribution. P3: the placebo-date distribution. No reserved
  data.

## Multiplicity
- Trials in this lane: 33 = P1 2 + robustness 7 + P2 1 + P3 1 + events 13 + P4 2 + P5 7. Program trials before this
  lane: 9,786,821 (`registry.program_trials()`). Nothing here is a pass; the lane can only support or weaken H-STAKE
  as an input for a later forward test.

## Forecast (outside view, written before the freeze)
- Prior that staking hedges set a material part of Kraken's discount (pi) 0.2: Kraken stakes mostly large L1 coins
  whose discounts are small; KRAKENWHY found the decay broad across coins; the bound above caps the effect at about
  1.2 bp/day. Power at -1 about 0.16.
- F360: P1 CONSISTENT, p 0.10 (0.2 x 0.16 + 0.8 x 0.05, plus some room for a confound between staking and L1 size).
- F361: P1 point estimate b < 0, p 0.55.
- F362: P3 events: share with the predicted sign >= 0.6, p 0.35.
- F363: P4 staked dummy t >= 1.645, p 0.20.
- F364: P5 mean slope over Earn venues below the mean over dydx/lighter, p 0.45.
- F365: P1 CI95 excludes -1 (full pass-through rejected), p 0.20.

## What a result changes
- CONSISTENT: a structural, ex ante coin selector (Kraken's posted staking rate) to propose against R275's trailing
  14-day mean, as a forward lane with its own power and read date on Kraken/HL rows after R569's reserve (2027-06-30).
- NULL/REVERSED: staking demand is not why Kraken pays the carry; the decay is not a staking flow drying up.

## Implementation
- `scripts/run_x_stakehedge.py run` verifies this file's sha256 first, refuses a second read
  (`results/.read_started`), and writes `results/summary.json`, `coin_month.csv`, `events.csv`.
- Input sha256 at freeze: `scripts/run_x_stakehedge.py` ca7c53d53495796b61fbb7023860b3b098b11ffdb5cd4dd34958f709020ddfb9,
  `scripts/stake_hedge_fetch.py` 79b28173eb2d7d06b5c423c096577c3457084eb1b0d2b30682fb34493fd1547b,
  `scripts/kraken_who_pays.py` 81b5698ab6b1c7e1dce4b49ead1c1a50507782b9e8e583e932c7fb11592a6608,
  `lab/prereg.py` 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508,
  `data/stake_hedge_20261223/staking_snapshots.csv` bceffc33a04685e96b221ad5532366d0ecdfc118313b5413b91913714b5a368a,
  `data/stake_hedge_20261223/staking_table.csv` f212512c736825fb12dc63128832922438c3d9d1e11ab40c612c3339bce3c86e,
  `data/hedge_demand_20261223/panel_day.csv.gz` 706556a1081c04cdcf97b1d4502d5cd9ae0a9968350bf7884d600201d21d172d,
  `data/kraken_analytics_20261222/universe.csv` d6bb345884f78facbbefc74882f79c091dd433887a66dc9515ceca0db0939e68,
  `experiments/x_stakehedge_v1/power.json` ce0698ae975b55efeefccec8b49b72c216d6680c35c3a844d8b430a53f65b8e4,
  `data/stake_hedge_20261223/defillama/pools.json` b403b97af946289bc3f62da81f94ac5c9e1e71bbe213e2e6988fad6a7f5356a1.
- A placebo dry run (staking rates reassigned to random unstaked coins, output discarded) checked that the code runs
  end to end; no real staking-gap statistic was computed before the freeze.
