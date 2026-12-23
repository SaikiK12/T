# PREREG: passive_hl_touch_fwd (R892). The passive-entry saving at Hyperliquid's touch, every hour, on the carry's 39 coins, both sides

Freeze with `lab.prereg.freeze()` before the first snapshot. Never edited afterwards; a change is a new lane.

- **Registry id:** R892
- **Gate:** 1 forward, a cost measurement. It trades nothing. It reads only Hyperliquid's public `l2Book` and
  `candleSnapshot` and writes only `experiments/passive_hl_touch_fwd/journal/`.
- **Owner (single writer):** Kiro (campaign unit HLTOUCH, wave 7), then `.github/workflows/kiro-hl-touch.yml`.
- **Date registered (UTC):** 2026-12-23

**Methods:** M1184 (the hourly panel, proposed by R882); M1112 (the skew-calibrated sequential bar below); M1113
(the per-coin touch map, reported). M1183/R882 is the ticket-driven monitor; M555/R513/R514 are the Kraken twins.

## Question
Does a buy (sell) order resting at Hyperliquid's best bid (ask) for up to 1 hour, with a taker fallback, cost less
than an immediate $1,000 taker order on the carry's coins, by a margin this lane can tell from zero?

## Why
- **The carry pays 7.6 bp a leg-side on its Hyperliquid legs** (R510, CAPACITY: the $1,000 walk plus the 4.5 bp
  taker fee) and earns about 0.6-2.5 bp/day over cash.
- **R882 cannot decide a 1-4 bp saving.** Its legs come on about 7 of 32 days, its MDE80 is 34 bp at 30 days, and
  R514's rule passes a zero saving 15.9% of the time on that skewed series (`experiments/passive_hl_fwd/power.json`).
- **The decisive design** named by R882 (M1184): every coin, both sides, every hour, decided on daily means.

## Universe (`universe.csv`, fixed)
- The 39 coins that R509 (`experiments/xfund_eea_fwd/journal/tickets.csv`) and R512
  (`experiments/xfund_eea3_fwd/journal/tickets.csv`) traded with a Hyperliquid leg, runs up to 2026-12-22. R512's 13
  are a subset of R509's 39. Only the columns run/action/coin/long/short were read.
- Hyperliquid names from R509's symbol file `experiments/xfund_eea_v1/symbols.csv` (for example `kNEIRO`,
  `kFLOKI`). All 39 are main-dex names (no `dex:` prefix).
- Listing status today is not checked (no live call before the freeze). A coin whose book comes back empty or fails
  is skipped for that hour and logged; the read reports per-coin coverage.

## Rule (`scripts/forward_passive_hl_touch.py`)
It reuses R882's frozen `scripts/forward_passive_hl.py`, imported and not edited: the `l2Book` reader with its
0.5 s pause (`book`, `lab.kraken.hl_book`, 20 levels a side), the `candleSnapshot` parser (`candles`), and the fill
and fallback rule with its fees (`evaluate_one`). R514's journal writer is reused too.
- **Snapshot.** Each run, for each coin without a snapshot in the current UTC hour: the best bid and ask, the mid,
  and the $1,000 walk on each side (the average fill against the mid in bp; empty when 20 levels hold less). One row
  per side, in `journal/snapshots/<UTC date>.csv`. The snapshot time t is taken just after the book request returns
  (R882's reader then pauses 0.5 s).
- **Evaluation**, for H = 1 h (decisive) and 6 h (reported), at least H + 5 min after t and at most 3 days after it:
  - **The passive order** rests at the best bid (buy) or best ask (sell) of the snapshot.
  - **Filled** when a 5-minute trade candle with volume > 0, opening at or after t and closing by t + H (so closing
    in (t, t + H]), has its low strictly below a buy limit (its high strictly above a sell limit). Cost:
    side × (limit / mid − 1) + the 1.5 bp maker fee.
  - **Otherwise a taker order at t + H.** Cost: side × (P_{t+H} / mid − 1) + the walk + the 4.5 bp taker fee.
    P_{t+H} is the open of the last 1-minute trade candle opening at or before t + H; without one, the close of the
    last 5-minute candle in the window; without one, the mid (`px_src` records which). A window without any print
    is a miss.
  - **No walk** (20 levels under $1,000): the taker cost is 21 bp, as R882 and R514.
  - **saving** = walk + 4.5 bp − passive cost, in bp per leg-side.
  - **No candle at all** returned for a coin: nothing is written; retried at the next run until the 3-day limit.
  - Rows go to `journal/evaluations/<UTC date of the snapshot>.csv`.
- **Requests.** At most 39 `l2Book` and 78 `candleSnapshot` requests a run, 0.5 s apart for books and 1.5 s apart
  for candles, so at most about 2 a second (weights recalled from Hyperliquid's API docs, not fetched: 2 per
  `l2Book`, 20 per `candleSnapshot`, 1,200 a minute).
- **Fees.** Hyperliquid perps, base rate, tier 0: maker 0.015%, taker 0.045%, R882's record
  (`experiments/passive_hl_fwd/fees_page.json`, sha256 of the page `b086a412…`, fetched 2026-12-23T04:16:24Z and
  04:24:29Z). No staking or referral discount.

## Timing
- The workflow runs at minute 41 of every hour, plus a manual dispatch. GitHub starts this repository's scheduled
  runs 40-90 minutes late and drops some (`claude-clock.yml`). The snapshot time is the run's time, which has nothing
  to do with the market's state, so a late run is still a valid draw of an entry time.
- Each run must finish in under 10 minutes (job timeout 10 min, script timeout 7 min).

## Decision (`--read`)
- **The series.** For each UTC date (of the snapshot), the mean saving at H = 1 h over all coins and both sides,
  equal weight per evaluated leg-side.
- **A scored day** has H = 1 h evaluations from at least 6 distinct snapshot hours, and is final: 4 days after the
  date starts (no evaluation is written after 3 days). Scored days are taken in date order; unscored dates are
  skipped.
- **Sequential rule.** On each scored day d = 30, 31, ..., 90 in order:
  - **PASS** at the first d where the mean of the first d scored days is above 0 and its Newey-West t (lag 5,
    `lab.stats.newey_west_t`) is at least **3.55**;
  - **FAIL** at the first d where that mean is at or below 0;
  - **FAIL** at d = 90 without a PASS;
  - **RUNNING** before day 30.
- **NO_DECISION** if the lane has fewer than 90 scored days and no verdict on 2027-09-30 (the recorder stopped). A
  monitor's result, recorded like any other.
- H = 6 h is reported with the same rule, not decided on.
- **What a PASS earns.** Evidence that the carry's Hyperliquid legs can be entered at the touch for less than a taker
  order. The next carry lane (a new id) could charge passive-then-taker costs on them. No money.

## Power and calibration (before the freeze: `scripts/passive_hl_touch_power.py`, seed 20261223, `power.json`)
- **Proxy.** No Hyperliquid row was read. HLPASSIVE's hourly panel (`panel_hourly`) on all 39 coins: every Kraken
  1-hour trade candle with volume > 0, 2026-01-01..2026-09-30 (`data/deepbid_20261223/kraken_trade_1h`, pyarrow
  filter), both sides; a buy resting hs below the open fills when the hour's low is below it (saving = 3.1 walk + hs
  + 3.0 bp), else saving = −(close / open − 1); a sell is the mirror. 177,508 coin-hours, 273 days.
  - hs = 2 bp: fill rate 67.6%, SD 85 bp per leg-side, **6.8 bp per daily mean**, skew of daily means −0.80.
  - Days of 6 random hours (the scoring minimum): SD 9.9 bp, skew −1.72.
  - hs = 10 bp: fill rate 63.2%, SD 6.9 / 10.0 bp, skew −0.88 / −1.30.
  - The proxy's own mean (−24 to −28 bp, Kraken's trade-print bounce) is not used: paths are centred.
  - HLPASSIVE's run used the 17 coins of its sampled ticket days (`passive_hl_fwd/power.json`, field `coins`), not
    39 as its PREREG says; on 39 coins the daily SD is 6.8 bp against its 7.1.
- **Null.** 4,000 paths of 90 daily means drawn from the centred pool, moving blocks of 1 and 5 days, in 8 variants
  (hs 2 or 10 bp, 24 or 6 hours a day, block 1 or 5), each run through the sequential rule above.
- **False PASS at zero saving:**
  - R514/R882's rule (t ≥ 2.0, days 30-60): 13.8-18.6% across the variants.
  - This rule with t ≥ 2.0: 16.1-21.1%.
  - This rule with **t ≥ 3.55**, the smallest bar on a 0.05 grid with at most 5% in every variant: 2.2-4.9%
    (primary variant hs 2, 24 hours, blocks of 5: 2.9%).
- **P(PASS) by true mean saving δ, primary variant** (6-hour days in brackets):

  | δ (bp per leg-side) | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
  |---|---|---|---|---|---|---|---|
  | PASS by day 30 | 1.3% | 4.1% | 11.5% | 22.9% | 36.3% | 49.7% | 62.8% |
  | PASS by day 90 | 2.9% (4.9%) | 11.9% (12.1%) | 32.2% (24.7%) | 57.7% (40.3%) | 80.2% (59.6%) | 92.2% (76.4%) | 97.7% (88.3%) |

  - MDE80 by day 90: **4.0 bp** (5.5 bp with 6-hour days). At a fixed 30 days: 7.75 bp (10.0).
  - The early FAIL (mean ≤ 0 at any look) costs power: at δ = 2 bp the rule FAILs 68% of the time.
  - HLPASSIVE's "MDE80 4.0 bp at 30 days, 2.5 at 90" used t ≥ 2.0, which is anti-conservative here; calibrated,
    the same design reaches 4.0 bp only by day 90.
- **Martingale ceiling** (a bound for the read): E[saving] ≤ P(fill) × (walk + taker − maker) ≈ 0.68 × 6.1 =
  4.1 bp. Adverse selection only lowers it. So the lane PASSes a saving near the ceiling 80% of the time by day 90,
  and FAILs a saving of 2 bp or less in most paths.
- **Calendar.** If the recorder starts on 2026-12-24 and every date is scored: the 30th scored date is 2027-01-22,
  decidable from 2027-01-26; the 90th is 2027-03-23, decidable from 2027-03-27.

## Expectations
- **Forecasts**, written before the first snapshot:
  - F356 (R892-pass): the H = 1 h verdict is PASS. p = 0.30.
  - F357 (R892-decided): the lane has a PASS or FAIL verdict by 2027-04-30. p = 0.75.
  - F358 (R892-fill): the H = 1 h fill rate over the scored days used by the decision is at least 60%. p = 0.65.
  - F359 (R892-ceiling): the decision's mean saving at H = 1 h is below P(fill) × (mean walk + 3.0 bp) from the
    same evaluations. p = 0.80.

## Not checked before the freeze
- **No live Hyperliquid call was made.** The parsers are R882's, tested on mocked responses in Hyperliquid's
  documented format (`tests/test_forward_passive_hl.py`, `tests/test_forward_passive_hl_touch.py`). The recorder's
  first scheduled run is the live test.
- **How many hours GitHub delivers a day.** Days with fewer than 6 snapshot hours are not scored.
- **Hyperliquid's request weights** are recalled from its documentation, neither fetched nor measured. A 429
  makes the run skip coins; the next hour retries.
- **Our own order is not in the market.** Queue position is not modelled; the trade-through fill avoids it.
- **The proxy is Kraken's tape**, not Hyperliquid's.

## Costs at 1x, 2x and 3x (reported in FINDINGS, not decided on)
The FINDINGS will report the saving with the walk and both fees multiplied by 2 and 3 (spread and drift unchanged),
against the cash hurdle (3-month T-bill about 1.13 bp/day) and the stake's bar (1.52 bp/day) as an increment to the
carry.

## Trials
- **This round:** 1.
- **Program trials** before it: 9,786,763; after it: 9,786,764.

## Code and inputs
The workflow is not hashed: its schedule may be repaired without changing the rule.

| File | sha256 |
|---|---|
| `scripts/forward_passive_hl_touch.py` | 6b273c7c9ba4a86f99f4a7c26450b9c2b94268661434c1f37b57d8a00524915e |
| `tests/test_forward_passive_hl_touch.py` | 62b1ea1cb2ad4c4112718f65e2cf78959fff5981a17828d419e85fffef3ebd3e |
| `scripts/forward_passive_hl.py` | e28e3eb5e51f5ffe42ac6031adcda034db52445758b60b590b0d0fe622c3a63b |
| `scripts/forward_passive_kraken.py` | d19ad1058cee04ae5982575c3c4bfb13a247cd22cd803bfceaba8dbab5eb3c5a |
| `lab/kraken.py` | 92ecfe0cfa2dae1f3ceef23f177fa84ad19f283d07036b2c1383566e022d0707 |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `scripts/passive_hl_touch_power.py` | 2d3df45073a7896e39bf8a55a1c8569ce93143f548ab91b62d5c0c9b70ea0080 |
| `experiments/passive_hl_touch_fwd/power.json` | 0e4eb9eb40cfaa458fbfaeba99dce52c991c5637536c2dfdd907d7dd745b2cb3 |
| `experiments/passive_hl_touch_fwd/universe.csv` | 6f734318f1f0b9efe52d3b0d150f8d2ccdcca2b0475220485597bce8740ca095 |
| `experiments/passive_hl_fwd/fees_page.json` | 18593e3621d677b4072bcfcac78cb37d42dc2932b65f597c901dd54f913e4a46 |
| `experiments/xfund_eea_v1/symbols.csv` | cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0 |
