# PREREG: ps_poststress_v1 (limits to arbitrage after dated stress days)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R861
- **Owner (single writer):** Kiro unit POSTSTRESS (edge campaign wave 5), branch kiro/w5-poststress
- **Date registered (UTC):** 2026-12-22

## Question
After a dated market stress day, do cross-venue perp funding gaps widen and re-compress slowly (Shleifer-Vishny 1997,
Brunnermeier-Pedersen 2009, Duffie 2010, Mitchell-Pedersen-Pulvino 2007), and does R275's carry rule, opened only
for N days after a stress day, earn more per day net of measured costs than the always-on book earns on normal days,
at 2x costs? Gate 0 (a screen on seen data, labelled exploratory, docs/GATES.md).

## Stress-day rule (fixed here, before any outcome below is read)
- Market index: equal-weight mean of the hourly log returns of Binance BTCUSDT and ETHUSDT (`data/klines_1h`), rows
  2021-01-01 <= t < 2026-10-01 only (pyarrow filter at read time; 2020 is reserved and never read).
- r24(h) = sum of the index's hourly log returns over the 24 bars ending with bar h. dd24(D) = min of r24(h) over
  the bars h that open in UTC day D (D >= 2021-01-02).
- **Stress day:** dd24(D) <= ln(0.90), a 24-hour fall of 10% or more.
- **Event:** a stress day with no stress day in the 30 calendar days before it. Event time k = 0 is that day. The
  stress day is known at the end of D; every rule below acts from D + 1.
- Reported beside it, deciding nothing: the event lists at 8%, 12% and 15%; the named public days 2021-05-19,
  2022-05-09 (LUNA), 2022-11-08 (FTX), 2024-08-05, 2025-03-26 (Hyperliquid JELLY), 2025-10-10; venue-failure dates
  from `docs/reviews/vault_hazard_20261222/events.csv` (group "bad debt / liquidation cascade"); Tardis first-of-month
  liquidation totals (`data/tardis_free/liquidations`, binance-futures, bybit, okex-swap), which cannot define a
  stress day because they hold one day a month.
- **Normal day:** a day outside [s - 10, s + 60] for every stress day s.

## Outcomes, event time k = -10..+60 (rows before 2026-10-01; vault rows up to 2026-11-10)
- (a) Cross-venue funding gaps, `data/allvenue_funding/panel_funding_hourly.parquet`, perp venues, guard in {ref,
  pass}. Daily funding f (bp/day) of an (asset, venue) = 1e4 x the sum of rate_per_hour over the UTC day's hours.
  For each asset and each pair of venues with both values that day, gap = |f_i - f_j|. Per day: the mean gap, the
  dispersion (mean over assets with >= 2 venues of the sd across venues) and the share of pairs whose gap exceeds
  R275's round trip amortized over 14 days, 4 x 7 / 14 = 2 bp/day at 1x, 4 at 2x, 6 at 3x.
- (b) Perp-spot basis, `panel_bars_daily.parquet`: ln(perp close / spot close) in bp for Binance perp vs Binance
  spot and OKX perp vs OKX spot, same asset, guard in {ref, pass}; per day the mean of |basis| and the mean basis.
- (c) R275's rule on `lab.xfund_v3`: L 14 days, threshold 5%/yr, K 20, corr guard 30 days / 0.9 / 20 obs, stale exit
  3 days, identity gap tolerance 20%. Primary venue set {binance, gate, hyperliquid, mexc} (R275's four), joined on
  the `asset` key of each venue's contracts.csv (Hyperliquid main dex only). Secondary: gate + hyperliquid (R278 A).
  Daily net per unit of two-leg capital = (gross - cost x legs) / (2K).
- (d) House vaults: `data/vaults_20261222/llp_daily_returns.csv` (daily) and `hlp_alltime.csv` (14-day steps), cut at
  2026-11-10 (docs/reviews/vaults_repro_20261222.md section 0).

## Costs
Base cost 7 bp per leg per side (R275's 1x), at 1x / 2x / 3x. Measured stress spreads: the Abdi-Ranaldo (2017)
close-high-low estimator on the four book venues' perp daily bars, per venue-day
S = sqrt(max(0, 4 x mean over assets of (c_t - eta_t)(c_t - eta_{t+1}))), eta = (ln high + ln low) / 2, c = ln close;
the day's multiplier m(D) = max(1, median over venues of S(D) / that venue's median S on normal days). The
"measured" cost of a trade on day D is k x 7 bp x m(D). The decision uses k = 2 with m(D).

## Event-study statistics
- excess_E(k) = x(E + k) - mean of x over k in [-10, -1] of the same event; the profile is the mean over events.
- Widening = mean over events of the mean excess over k in [1, 5].
- Half-life: fit profile(k) = a exp(-lambda (k - k0)) + b over k = k0..60, k0 = the argmax of the profile over 0..5,
  by least squares; half-life = ln 2 / lambda (NaN when lambda <= 0 or the fit fails).
- Post-stress premium: the R275 book's mean daily net over k in [1, 30] minus its mean over normal days, per cost.
- Inference: event-cluster bootstrap (resample whole events with replacement), 2,000 replicas, seed 20261222;
  percentile 90% intervals. Overlapping windows are kept; the cluster is the event.

## Dynamic rule (closed list)
- ON(D) = 1 when some stress day s has s + 1 <= D <= s + N, N in {14, 30, 60}.
- V_open(N): R275's book run with entries only on ON days; on the first day ON turns 0 every open pair exits that day
  (costs charged). Everything else as the always-on book.
- Compared with always-on (R275's book every day) and never-on (cash, 0; T-bill 1.13 bp/day and the stake bar 1.52
  bp/day shown).
- Raising exposure = always-on + V_open(N) as a second book; its increment over always-on is V_open(N).
- **Gate-0 criterion (primary: V_open(30), four-venue book, 2x measured costs), PASS0 when all hold:**
  1. mean net per ON day >= 1.52 bp/day;
  2. mean net per ON day minus always-on mean net per normal day > 0, event-cluster bootstrap one-sided p <= 0.05/3;
  3. leave-one-event-out minimum of the ON-day mean > 0.
  Otherwise NULL0. N = 14 and 60 and the gate + hyperliquid book are reported and decide nothing.

## Liquidation and after-shocks
- After-shock frequency: the share of events with another stress day within 1..N days, N in {14, 30, 60}.
- Each V_open(30) trade's worst adverse leg move while held (daily high for the short leg, low for the long leg,
  `panel_bars_daily`), against `lab.liquidation` isolated distances (long (m - mm)/(1 - mm), short (m - mm)/(1 + mm))
  at leverage 2, 3, 5 per leg, mm = 1%: the count of trades that would be liquidated.

## Proposal rule
Only if PASS0: a forward-lane proposal on non-denylisted venues (`research/discovery/radar/denylist.csv`) with power
from `lab.power` at 2-4 events a year; nothing is frozen unless power >= 0.5 within 2 years.

## Multiplicity
6 trials (V_open N 14/30/60 x two books). The event-study profiles are measurements. Program trials before this
lane: 9,786,579 (`registry.program_trials()`). Earlier, different designs: R303 (post-cascade long basket, NULL),
R308 (1-day reversal after stress, NULL), R650-R652 (second-to-minute liquidation bursts, NULL), R567 (crash price
partings, NULL), R487 (ADL bound, PARTIAL).

## Forecast (outside view, written before the freeze)
- Family: carry. Campaign 1 found the unconditional carry fades from 2025; carry's IS-to-forward shrinkage beta is
  0.18 (docs/reviews/truth_math_20261222.md). Prior that a post-stress premium exists and clears 2x costs: 0.3.
- About 18 events at 10%; power is low for a 30-day window per event. P(PASS0) about 0.2. Worth its cost: the
  theory names a mechanism the lab never tested at days-to-weeks, and a null closes it cheaply.
