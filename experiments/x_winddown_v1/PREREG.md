# PREREG: x_winddown_v1, does a dYdX market's mid converge to the oracle by rule when governance winds it down?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R876
- **Owner (single writer):** Kiro unit WINDDOWN, branch `kiro/w10-winddown`
- **Date registered (UTC):** 2026-12-23

Method rows: M1245 (CHANGELOG's candidate, updated by this lane), M1224 (T1 gap into final settlement), M1225 (T2
frozen capture rule, hedged on Binance USD-M), M1226 (T3 funding in the wind-down window). Gate 0 on seen data only:
every request ended before 2026-10-01 and rows are cut again at read time. dYdX has no row in
`research/discovery/radar/denylist.csv` (checked 2026-12-23).

## Mechanism
A passed dYdX v4 proposal sets a clob pair to `STATUS_FINAL_SETTLEMENT` and disables its market-map oracle when the
vote ends; open positions then close at the frozen oracle price. Before that, makers leave and holders exit, so the
orderbook mid can sit away from the oracle. A position taken toward the oracle and hedged on another venue converges by
rule at a known time.

## Data (`data/wind_down_20261223`, scripts/winddown.py)
- Governance: `cosmos/gov/v1/proposals` (2 pages, proposals 9-410; sha256 in `fetch_log.jsonl` and the provenance
  file). Events: PASSED proposals with at least one `MsgUpdateClobPair` to final settlement and voting end before
  2026-10-01: 30 proposals, 203 (proposal, market) rows from the market-map messages or the title. Proposal 198 (15 low-
  activity clob pairs, 2025-01) names no ticker and is excluded; 347 (REJECTED) is replaced by 348.
- dYdX indexer per (proposal, market): 1h candles (`orderbookMidPriceClose`, trades, usdVolume,
  startingOpenInterest) and hourly funding with the oracle `price`, window submit - 14 d .. voting end + 1 d.
- Hedge: Binance USD-M monthly 1h klines (data.binance.vision), the first existing symbol among X, 1000X, 1000000X,
  1MX (pool list `allvenue_funding/binance/contracts.csv`); Binance funding from the pool with a pyarrow filter
  t < 2026-10-01.
- Fees: dYdX tier 1 taker 5 bp, maker 1 bp (`dydxprotocol/v4/feetiers/perpetual_fee_params`, fetched
  2026-12-23T12:51:26Z, sha256 f2428e38...; the docs fee URLs returned 404).

## Definitions
- Hour H = the close of a 1h candle. Gap g_H = 1e4 (mid_H - O_H) / O_H, with O_H the oracle of the funding tick whose
  effectiveAt floors to H.
- Wind-down window W: submit_time <= H < voting_end_time. Normal window N: submit - 14 d <= H < submit - 7 d.
- Settlement: the first funding tick with effectiveAt >= voting_end_time; its oracle O_T is the settlement price.
- Clusters: voting-end UTC day (proposals ending the same day merged; 24 days with data), CR1. Per-proposal clustering
  is reported as a check.

## Tests
- **T1 (gap):** per market, mean g over W; the cross-market mean, its share of negative signs, the mean |g|, W minus N
  (signed and absolute), by time to settlement (0-24, 24-48, 48-72, >72 h) and by terciles of the median hourly USD
  volume in N; pooled AR(1) of hourly W gaps within market (adjacent hours only). Gap nonzero if |t| >= 1.96.
- **T2 (money, decisive if at least 10 day clusters trade at 2x):** for k = 1, 2, 3 (round trip 19, 38, 57 bp), enter
  at the first H in W with H <= voting_end - 1 h, |g_H| > 19k + 10 bp and at least one trade in that candle, at mid_H,
  direction toward the oracle (long if mid < oracle). Hedge the same notional on Binance USD-M at the close of hour H,
  identity guard |hedge/multiplier/O_H - 1| < 10%. Exit the dYdX leg at O_T and the hedge at the first hourly close at
  or after the settlement tick. Net bp = lab.winddown.trade_bp (leg + hedge + both legs' funding over the hold - cost).
  Capital = the dYdX notional (two legs at 2x margin). Excess over cash = net - 1.13 bp x hold days.
  PASS if at 2x the mean excess > 0 with t >= 1.96 (day clusters) and the 3x mean excess > 0; FAIL otherwise;
  INCONCLUSIVE if fewer than 10 day clusters trade at 2x. Reported too: per proposal, net per capital-day
  (sum net / sum hold days), and an oracle-marked hedge (no basis, no hedge funding) as a descriptive upper bound.
- **T3 (funding):** per market mean hourly funding in W minus N (signed and absolute), day clusters; |t| >= 1.96.
- **Capacity:** at the 2x entries, stake cap = min(10% of the entry candle's USD volume, 5% of open interest in USD);
  share of entries with a cap of at least 2,300 USD (about 2k EUR) and 58,000 USD (about 50k EUR).

## Power (`scripts/winddown.py power`, `power.json`; counts only, no gap, price or funding statistic computed)
- 203 rows; 197 with W mid and oracle; 200 with a settlement tick; 153 with Binance klines; 27 proposals and 24
  voting-end days with W data.
- MDE80 (one-sided 2.5%, Student-t df = clusters - 1) at a per-market sd of 40 / 80 / 160 bp: by day 23.8 / 47.5 /
  95.0 bp; by market 8.0 / 16.0 / 31.9 bp. The sd is unknown before the freeze (80 bp is CHANGELOG's assumption).
- At sd 80 bp the lane detects a mean net excess of about 48 bp per trade; the 2x round trip is 38 bp. A smaller true
  edge reads FAIL or INCONCLUSIVE. T2's trade count depends on the gaps themselves, so its power is known only after
  the run.

## Trials
22 (T1 14, T2 6, T3 2, capacity descriptive 0; plus the oracle-hedge variant reported, not decided). Read against
`registry.program_trials()`.

## Forecasts (written before any gap statistic)
- F478: T1 mean W gap is negative (mid below the oracle), p 0.55.
- F479: T2 at 2x is PASS, p 0.15.
- F480: T3 |funding| in W exceeds N (t >= 1.96), p 0.40.
