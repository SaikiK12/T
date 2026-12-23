# PREREG: x_cascade_v1, real-time endogeneity and leverage gauges against the days that liquidate a 2x carry leg

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R870
- **Owner (single writer):** Kiro unit CASCADE, branch `kiro/w6-cascade`
- **Date registered (UTC):** 2026-12-23

Method rows: M1250 (G1), M1251 (G1c), M1252 (G2), M1253 (G3), M1254 (dynamic 2x/1x cap). Forecasts F440-F443.
Gate 0 on seen data (rows before 2026-10-01 only); a pass decides nothing about money and reads no reserved sample.

## Question
Does a gauge of endogeneity (branching ratio n of extreme 1-minute moves) or of leverage build-up (Kraken open
interest relative to volume, Kraken liquidation share), known at the close of day t-1, raise the probability that day
t brings a Kraken-long or Hyperliquid-short carry leg near its 2x liquidation distance, beyond TAILEVT's conditional
EVT forecast (`docs/reviews/tail_evt_20261222.md`, `data/tail_evt_20261222/derived/forecasts_k1.parquet`)? And does a
cap of 2x down to 1x while the gauge is high beat static 2x and static 1x on the seen path?

## Known before freezing (outcomes only, no gauge read)
- Event count (TAILEVT k = 1 rows, y = adverse excursion / 2x liquidation distance `liq_dist(2, mm, side)`):
  - broad basket (101 coins, 852 days): 1 day with y >= 0.8 (Kraken long 0.979 on 2025-10-10), none with y >= 1.
    **The basket is a monitor, not a test**: descriptive only.
  - coin pairs, isolated: Kraken long 86 rows on 12 days with y >= 0.8 (43 rows on 2 days >= 1); HL short 377 rows on
    233 days (206 rows on 153 days >= 1); both legs 242 days >= 0.8; 99% EVT VaR violated on 364 days. 2025-10-10
    alone carries 67 of the 463 rows >= 0.8; the five worst days carry 25%.
- Power (placebo day-level AR(1) gauge, phi 0.9, 20 draws, the primary logit below): 140,703 leg-days, 463 events,
  1,004 days; clustered SE of the gauge coefficient 0.143, so the minimum detectable effect at 80% power and one-sided
  alpha 0.0125 is 0.44 per sd of the gauge (odds ratio 1.56 per sd).

## Data (all filtered at read time to rows before 2026-10-01)
- `data/klines_1m/{BTC,ETH,SOL}USDT.parquet` (Binance USD-M 1m, `t` = open time ms), 2023-11-01 to 2026-09-30.
- `data/kraken_analytics_20261222/daily/{open-interest,trade-volume,liquidation-volume}/PF_*.json` (bucket start ts;
  a bucket is used only when ts + 86400 <= 2026-10-01T00:00Z).
- Outcomes and the EVT control: `data/tail_evt_20261222/derived/forecasts_k1.parquet` (TAILEVT, frozen output).

## Gauges (each known at 24:00 UTC of day t-1, the origin of TAILEVT's forecast for day t)
- **G1 `hawkes_n` (M1250).** Per symbol, an extreme minute has |log close_m / close_{m-1}| above the 99.5th
  percentile of |r| over the 30 days ending at 24:00 of t-1. Events of BTC, ETH and SOL are pooled (market-wide
  gauge), event times jittered uniformly inside their minute (seed 20261223), and the exponential-kernel Hawkes
  (`lab.hawkes.fit_exp`, Filimonov-Sornette 2012 eq. (3)) is fitted by ML on the 7 days t-7..t-1 (time unit the
  minute, beta <= 1 per minute, so the kernel cannot resolve the sub-minute coincidences that jitter and the pooling of
  three symbols create: FS 2015 sec. 4.2 bundling). Gauge = n-hat. Missing when fewer than 20 events.
- **G1c `count_n` (M1251).** The model-free count estimator n = 1 - sqrt(E/V) (`lab.hawkes.count_branching`; HBB
  2013 eq. (7)) on the 168 hourly counts of the same pooled events over t-7..t-1.
- **G2 `oi_vol` (M1252), per coin.** log(Kraken open interest close of day t-1 / mean Kraken trade volume over
  t-7..t-1), z-scored against the same coin's values on the 90 days ending t-1 (at least 60 needed).
- **G3 `liq_share` (M1253), per coin.** log(1e-4 + Kraken liquidation volume / trade volume of day t-1), z-scored the
  same way.
- G2 and G3 belong to the coin's pair (both legs). For the basket, the cross-coin median z.
- Pitfalls handled (Filimonov-Sornette 2015, arXiv:1308.6756, sec. 3-4): outliers and regime shifts of the baseline
  bias n upward. The percentile threshold is re-estimated daily on 30 days, the fit window is short (7 days), the
  kernel is exponential (the power-law kernel's regularisation and edge effects bias n most), and n is read as a
  short-memory gauge, not as a distance to criticality (HBB 2013 sec. III: an exponential kernel on short windows sees
  only short-memory reflexivity). The power-law kernel is tested on simulated data only.

## Outcomes (per leg-day, coin pairs, Kraken long = venue kraken side down, HL short = venue hyperliquid side up)
- Primary: near = 1{y >= 0.8}, y = x / liq_dist(2, mm, side) with TAILEVT's x and mm.
- Secondary: liquidation 1{y >= 1}; TAILEVT's 99% EVT VaR violation 1{x > evt_var_0.99}.

## Tests
- **Primary, per gauge:** logit near ~ 1 + 1{Kraken leg} + log(evt_es_0.99) + g, g = gauge divided by its sample sd,
  Newton-Raphson ML, CR1 standard errors clustered by calendar day (`lab.hawkes.logit_cluster`). Rows with a missing
  gauge are dropped (counts reported). Same model for the two secondary outcomes.
- **Dynamic book, per gauge (M1254):** each coin pair, isolated margin, daily rebalance (k = 1): L_t = 1 when G_t is
  above the 90th percentile of the same gauge series over the 365 days ending t-1 (at least 180 values; else 2),
  else 2. The replay is TAILEVT's `interval_book` (`scripts/tail_evt_run.py:454`): a leg is liquidated when x >=
  liq_dist(L, mm), losing N mm (1 -/+ d) plus `LIQ_EXTRA` per liquidated notional; notional changes cost `COST` per unit;
  carry `CARRY_1X_BP` x effective leverage; equal-weight book across pairs per day. Compared on the same pair-days with
  static 1x and static 2x at costs x1, x2, x3: net bp/day, liquidations, liquidations per pair-year, worst y.
- **Parity check first:** static 1x and 2x on all rows must reproduce TAILEVT's `policy.csv` (coins, k = 1: 20 and 185
  liquidations) before any gauge book is read.
- **Basket (descriptive):** each gauge's value and trailing-365-day percentile on 2025-10-10 and on the five days with
  the largest basket y.

## Pass rule
A gauge PASSES gate 0 if both hold: (a) the primary coefficient is positive with a clustered t >= 2.24 (one-sided
0.0125, Bonferroni over the four gauges); (b) its dynamic book has fewer liquidations than static 2x and a net bp/day
at 2x costs above both static 2x and static 1x on the same pair-days. Otherwise NULL0. A pass becomes a forward-lane
proposal with its power and read date; nothing here reads data from 2026-10-01 on.

## Trials
16: 4 gauges x 3 outcomes (logits) + 4 dynamic books. Primary family 8 (4 logits + 4 books). Read against
`registry.program_trials()`.

## Not in scope
Binance 5-minute metrics (open interest, long/short) and liquidation snapshots are not fetched in this lane; the Kraken
mark (TAILEVT's x uses the panel's trade lows), intraday order of moves across coins, and k = 3, 7 books.
