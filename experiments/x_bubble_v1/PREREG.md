# PREREG: x_bubble_v1, real-time LPPLS confidence indicator against 30-day crashes and rebounds of BTC, ETH and alts

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R890
- **Owner (single writer):** Kiro unit BUBBLE, branch `kiro/w7-bubble`
- **Date registered (UTC):** 2026-12-23

Method rows: M1255 (daily CI+ crash warning), M1256 (4-hour CI+), M1257 (CI- rebound warning), M1258 (de-risking
long book), M1259 (carry 2x/1x cap). Forecasts F455-F457. Gate 0 on seen data (rows before 2026-10-01 only); a pass
decides nothing about money, reads no reserved sample, and becomes a forward-lane proposal with its power and read date.

## Question
Does the LPPLS confidence indicator, computed at each date from past prices only, rank the dates that precede a
drawdown of at least 20% within 30 days better than the best of a volatility, a run-up and R800's trend baseline, and
does stepping out of a long book while it warns beat always-long and R800's trend rule net of 2x costs?

## Prior work and sources
- Model and fit: Filimonov and Sornette (2013), Physica A 392, arXiv:1108.0099 v3, sec. IV.1, eqs. 12-17 (read in the
  arXiv HTML copy, 2026-12-23): ln p = A + B f + C1 g + C2 h, f = (tc - t)^m, g = f cos(omega ln(tc - t)),
  h = f sin(omega ln(tc - t)); the four linear parameters are slaved to (tc, m, omega) by the 4x4 normal equations
  (eq. 17). Johansen, Ledoit and Sornette (2000) for the model's origin (not re-read here).
- Confidence indicator: Sornette et al. (2015, Shanghai 2015 post-mortem): the share of fitting windows whose
  calibration passes filter conditions, positive bubble B < 0, negative bubble B > 0. Demos and Sornette (2017) for
  birth vs burst. Bitcoin: Gerlach, Demos and Sornette (arXiv 1804.06261), Wheatley et al. (arXiv 1803.05663), Shu and
  Zhu (arXiv 1905.09647 v2; abstract read 2026-12-23: the daily indicator "fails to provide effective warnings ... when
  the Bitcoin price suffers from a large fluctuation in a short time"; v2 proposes finer, 1h and 30 min, scales).
  **Not verified:** the exact filter constants of those papers' tables (their open copies were not reachable from this
  host in the time box: arXiv HTML 404 for 1905.09647 and 1803.05663). The constants below are this lane's own frozen
  choices in the ranges the brief gives; they are not a claim of exact replication.
- Lab: R800 `e_tsmom_long` (trend rule, data, costs), R870 `x_cascade_v1` (a daily 2x/1x cap lost to switching costs:
  25.6 bp per unit of notional on both legs; cap rule and book code reused), TAILEVT (`scripts/tail_evt_run.py`).
  The registry has no LPPLS or bubble row before this lane.

## Universe and data (all filtered at read time to rows before 2026-10-01)
- Daily (UTC day closes), R800's `data/e_longhist` (`docs/provenance/e_longhist.json`; read from
  `/projects/sandbox/wt-classics/data/e_longhist`, read-only): BTC = Bitstamp BTC/USD, ETH = Coinbase ETH-USD,
  alts = Binance spot BNB, XRP, ADA, DOGE, LINK, LTC (USDT). Eight assets, fixed now; survivors (a stated bias: the
  alts are coins that still trade).
- 4-hour: Binance USD-M BTCUSDT and ETHUSDT hourly klines (`data/klines_1h`, `docs/provenance/klines_1h.json`) grouped
  into 4h bars aligned to 00:00 UTC; a bar needs all four hourly closes. Its daily close is the 20:00 bar's close.
- Second-source check, done before this freeze (price levels only; `results/source_check.json`): perp-derived daily
  closes vs Bitstamp/Coinbase, 2,465 days 2020-01-01..2026-09-30: BTC median |log gap| 5.95 bp (p99 34.8), return
  correlation 0.99965; ETH 5.49 bp (p99 34.5), 0.99965. The eight daily files match the sha256 in `docs/provenance/e_longhist.json`;
  BTCUSDT and ETHUSDT hourly klines have 0 missing hours 2020-01-01..2026-09-30. R800's `results/source_check.json` covers Bitstamp vs Coinbase
  BTC and Coinbase vs Bitstamp ETH. The Binance alts have no second source (stated).
- Carry book (test H3): TAILEVT's `data/tail_evt_20261222/derived/forecasts_k1.parquet` through CASCADE's
  `outcomes()`, Kraken-long/HL-short coin pairs, 2024-01-01..2026-09-30.

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| CI+_d, CI-_d (LPPLS confidence) | close | as Universe, log price | the windows below, ending with the bar that closes by 24:00 UTC of day d | computed at the close of d | yes; positions use it from day d+2 | archive, survivors | a window with any missing bar makes the date ineligible |
| crash_d (outcome) | daily close | as above | min over s in (d, d+30] of P_s / max_{d<=u<=s} P_u <= 0.80 | known at d+30 | outcome only | as above | needs all 31 closes |
| rebound_d (outcome) | daily close | as above | max over s in (d, d+30] of P_s / min_{d<=u<=s} P_u >= 1.25 | known at d+30 | outcome only | as above | needs all 31 closes |
| VOL_d | daily close | as above | sqrt(365) std of 30 daily log returns ending d | close d | yes | as above | needs 30 returns |
| RUNUP_d | daily close | as above | ln(P_d / P_{d-90}) | close d | yes | as above | needs both |
| TREND_d (R800 BLEND long/flat) | daily close | as above | mean over L in {20, 60, 120} of 1[P_d / P_{d-L} > 1] | close d | yes; held over day d+2 (R800) | as above | needs P_{d-120} |

## Indicator (lab/lppls.py, frozen by hash)
Frozen inputs: `lab/lppls.py` sha256 a34d4486f039864aa219cb2f8784a9d69202e5f668162bd76be595bd672068cc; `tests/test_lppls.py` sha256 f775cf9a1f145bbb7667f1f314976fd8a85d64f234148c5b3adc2662ac09d296.
The runner `scripts/bubble_run.py` implements this text; any change to it after the freeze is listed in FINDINGS.
- Dates d: every 3rd UTC day from 2019-01-01 to 2026-09-29; scored (outcome known) to 2026-08-31.
- Windows: daily n in {40, 60, ..., 360} bars (17); 4h n in {60, 90, ..., 540} bars (17, 10 to 90 days).
- Fit per window: least squares on ln p, concentrated by eq. 17; search grid tc - t2 in {1, 2, 3, 5, 7, 10, 14, 19,
  25, 32, 40, 48} bars with tc - t2 <= 0.2 n, m in {0.05, 0.15, ..., 0.95}, omega in {2, 3, ..., 16}, then one 5x5x5
  zoom grid around each window's best point (lab/lppls.py constants).
- Qualified fit (filter): m in [0.1, 0.9]; omega in [6, 13]; 0 < tc - t2 <= 0.1 n; oscillations
  (omega / 2 pi) ln((tc - t1) / (tc - t2)) >= 2.5; damping m |B| / (omega |C|) >= 0.8, |C| = sqrt(C1^2 + C2^2).
- CI+ = share of the 17 windows with a qualified fit and B < 0; CI- = the share with B > 0.
- Warning: CI >= c* = 0.10 (2 or more of 17 windows), in force from d+2 to d+31 (30 days, extended by new warnings).
  Thresholds 0.05, 0.20, 0.30 are reported for precision and recall only (descriptive, not tests).
- Known-answer tests before this freeze: `tests/test_lppls.py` (6 tests; synthetic noisy LPPLS recovers tc within 2.5
  bars, m within 0.12, omega within 1.0; eq. 17 SSE equals a 7-parameter brute-force least squares to 1e-9; the grid fit
  is not worse than a dense brute-force grid; multi-window cumulative sums equal single-window fits; a hand-computed
  filter case; clean synthetic bubbles flag by sign).

## Tests (7 trials)
Inference by calendar blocks: a circular block bootstrap of 90-day blocks of dates, the same blocks for every asset,
B = 2,000, seed 20261223. One-sided p = share of draws with the difference <= 0.
- **H1_1d, H1_4h (primary, crash):** pooled AUC (Mann-Whitney, average ranks for ties) of CI+ for crash_d over all
  asset-dates, minus the best of AUC(VOL), AUC(RUNUP), AUC(1 - TREND) on the same rows. Pass: difference > 0 and
  p < 0.025 (Bonferroni over the two frequencies). Precision, recall and lift of warnings with bootstrap intervals.
- **H1n_1d, H1n_4h (secondary, rebound):** AUC of CI- for rebound_d minus the best of AUC(VOL), AUC(-RUNUP); same
  rule. This is the short-squeeze risk of the carry's short leg.
- **H2_1d, H2_4h (de-risking book, positive-skew use):** spot daily close-to-close returns, R800's portfolio
  arithmetic (equal weight over eligible assets, cash at 0, turnover against drifted weights). LPPLS book: weight 1,
  0 while a CI+ warning is in force. Comparators: always-long (weight 1) and R800's trend (weight TREND, no vol target,
  held over d+2). Costs one-way per unit turnover 12/24/36 bp (1x/2x/3x, R800). The 4h book holds BTC and ETH spot with
  the 4h warnings. Pass at 2x costs: Sharpe(LPPLS) - Sharpe(comparator) > 0 with p < 0.025 against both comparators
  (90-day blocks of days). Reported: mean bp/day, Sharpe, max drawdown, worst 30-day return, 30-day skew, exposure.
- **H3 (carry cap, b):** CASCADE's isolated 2x book (`cascade_run.book_frame`, `tail_evt_run.summarize_policy`, every
  change of leverage pays 25.6 bp per unit of notional on both legs, x1/x2/x3). L = 1 on days when a BTC daily CI+ or
  CI- warning is in force, else 2. Pass: fewer liquidations than static 2x and net bp/day at 2x costs above both
  static 2x and static 1x (CASCADE's rule).
- **Verdict:** de-risking PASS0 for a frequency iff H1 and H2 pass there; carry PASS0 iff H3 passes; otherwise NULL0.
  Read against `registry.program_trials()`.

## Power (before this freeze, from outcome labels only; `results/power.json`)
No indicator-outcome statistic was computed before this freeze. The outcome labels on the scored grid were counted for
power: daily 7,091 asset-dates, crash base rate 0.378 (2,681 dates, 232 episode starts), rebound 0.404; 4h 1,564 dates,
crash 0.235 (38 episode starts), rebound 0.301. The AUC of a persistent null score (EWMA alpha 0.1 of white noise per
asset, 200 draws on the real labels) has sd 0.019 (daily crash) and 0.049 (4h crash), so the minimum detectable AUC
difference at 80% power, two-sided 5%, two independent scores is about 0.076 daily and 0.196 at 4h. The 4h test is
weak; a 4h pass needs a large effect. The book test has no closed-form power; it is read as a gate-0 screen.

## Not done here
Exact replication of any paper's filter table; intraday (1h, 30 min) scales; more alts; bootstrap of the fit itself;
hysteresis or other warning hold periods; any reserved or post-2026-09-30 row.
