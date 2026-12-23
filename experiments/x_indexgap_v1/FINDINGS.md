# FINDINGS: x_indexgap_v1 (R894; T2 and T4 are PREREG labels R895 and R896 in the same registry row), is Kraken's funding discount its index (H-INDEX) or its perp (H-FLOW)?

PREREG `df655dda` frozen in 837780d30 after the power step and before any reference price G was read. Seen data only
(every row before 2026-10-01, filtered at read time). Run: `scripts/run_x_indexgap.py run` -> `results/summary.json`,
`coin.csv`, `coin_month.csv`, `monthly.csv`, `composition.csv`, `coin_hl_hourly.csv`. Post hoc (labelled):
`scripts/x_indexgap_posthoc.py` -> `results/posthoc.json`.

## Verdict
- **T1 (R894), frozen rule: MIXED; H-INDEX is not supported.** The rule needed S >= 0.5 under both references for
  INDEX and both upper bounds < 0.5 for FLOW.
  - Against **Binance spot** (G = BN, 92 coins), the index term carries **3%** of the cross-coin variance of Kraken's
    coin-mean funding premium. The 95% coin-bootstrap CI is -14% to 28%, so the perp term carries about 97%.
  - Against **Hyperliquid's perp** (G = HL, 104 coins), the point is 45%, but the CI runs from -6% to 150%. HL cannot
    decide.
  - The two references reconcile exactly. On the 91 common coins, HL's own premium over Binance spot moves with
    Kraken's premium: the slope is 0.30 and the corr 0.21 (post hoc). That slope equals the gap between the two
    shares on common coins (0.32 against 0.03). With G = HL, a discount that both perps share is booked as "index".
  - Read: about 70% of the cross-coin variation of Kraken's premium is Kraken's own perp price against the spot
    market. About 30% is a perp-wide discount that Hyperliquid's perp shares. Almost none is Kraken's index.
- **T2 (PREREG label R895, registered in R894's row): PARTIAL.** None of the published composition variables passes: number of constituent exchanges,
  USD-fiat share, Kraken in the index, Binance in the index.
  - Only the thin-coin proxy passes (Holm p 3e-5). Thinner Kraken perps have their index further above G: -0.97 bp
    per decade of daily USD volume under BN (t -5.24) and -2.68 under HL (t -4.51). R² is 0.23 and 0.29.
  - The index bias does not reach funding. Across coins, the index term and the perp term are negatively
    correlated: -0.58 (BN) and -0.85 (HL). Where the index sits above the spot price, Kraken's perp sits above it
    too.
- **T3: not run.** The frozen rule needed S >= 0.5 under both references. No selector and no money statistic was
  computed. R275's trailing 14-day mean stays CARRY_KHL's selector.
- **T4 (label R896, in R894's row), descriptive.** The 2026 compression is in the perp term. From January to September (BN, funding-
  equivalent bp/day):
  - the cross-coin SD of funding went from 30.0 to 8.6;
  - the SD of the flow term went from 32.5 to 11.7;
  - the SD of the index term went from 13.6 to 7.9;
  - the index share by month was 0.00-0.17 in every month.

## Numbers (primary premium P = Kraken's daily funding / 3, in bp; c = -ln(index/G), f = P - c)
| | G = BN (Binance spot x Kraken USDT/USD) | G = HL (HL perp x Kraken USDC/USD) |
|---|---|---|
| coins (>= 150 common days) | 92 | 104 |
| **S = Cov(P, c)/Var(P)**, CI95 | **0.03 (-0.14, 0.28)** | **0.45 (-0.06, 1.50)** |
| S on 91 common coins | 0.03 | 0.32 |
| S with the mark premium (sensitivity) | 0.20 (0.11, 0.35) | 0.48 (0.20, 0.88) |
| mean P / c / f, bp | -0.30 / -3.93 / +3.62 | -0.05 / -5.79 / +5.74 |
| cross-coin SD P / c / f, bp | 3.22 / 2.39 / 3.93 | 3.25 / 5.89 / 5.98 |
| corr(c, f) across coins (post hoc) | -0.58 | -0.85 |
| discount coin-months, frozen classes index / flow | 519: 461 / 58 | 556: 469 / 87 |
| same, month-demeaned (post hoc) index / flow / unclassified | 136 / 233 / 150 | 223 / 208 / 125 |

- Hourly HL split 2026-06..09 (mark-based, 107 coins): S 0.91 (0.44, 1.33). It uses the mark, which fails the
  second-source check on thin coins (below).
- The BN/HL class agreement on discount coin-months is 0.80. The cross-coin correlation of c under BN and HL is 0.60.

## Why the level shares and the frozen classes are not evidence
- c has a common level that the data cannot pin down. Kraken's USDT/USD closes averaged -6.1 bp from par over the
  window (monthly 0.0 to -10.6). Converting Binance's USDT prices at par instead moves the mean c from -3.9 bp to
  +2.2 bp (post hoc).
- The frozen coin-month rule (c/P >= 0.5) and the level shares (1.81 BN, 3.34 HL) read this common level. That is
  why 84-89% of discount months come out "index-driven".
- After removing each month's cross-coin mean, which the rule does not do, the index-driven share falls to 37% (BN)
  and 52% (HL) of the classified months.
- The decisive statistic S is a cross-coin covariance, so a common level does not affect it.

## Data checks
- **Index = charts v1 `spot`:** checked for BTC, ETH and DOGE: the trade/index and mark/index ratios match to < 1 bp.
- **Mark premium against Kraken's own funding (power_diag.json):**
  - On the 53 lower-noise coins, the coin-mean 3 x ln(mark/index) tracks the coin-mean funding (corr 0.97).
  - On all 106 coins it does not (corr -0.12). On thin coins (NEIRO, BRETT, SYRUP, BIO) the mark sits 40-60
    bp/day below the index while funding is positive.
  - The PREREG therefore made P (funding) primary before G was read.
- **Funding:** `panel_funding_hourly`, venue kraken, guard pass, days with >= 20 hourly rates.
- **Coins dropped:**
  - BN: 14 coins have no Binance USDT spot pair with 150 days (HYPE, MON, FARTCOIN, and others), and 5 have no
    funding rows that pass the guard.
  - HL: 3 coins short and 4 without funding.
- **Composition:** the Kraken EEA constituents page, Wayback 2026-07-18, gave 297 contracts and all 111 coins. Weights
  are not published per asset.
  - Between 2026-07-18 and the live page (2026-12-23), 107 of 111 coins changed their constituent count (mean
    -0.96).
  - The 2025-10-08 page parses to no rows, so no earlier change could be dated.
  - On 2026-02-02 Kraken's MTF index family was registered under the UK Benchmarks Regime, for linear futures listed
    on 2026-02-05. That is the only dated methodology change found. The month-by-month S shows no break around it.
- **Not checked:**
  - Kraken's per-asset index weights and outlier rules.
  - Whether the index converts USDT quotes to USD.
  - Intraday timing between the 23:00 candle close and the venues' daily closes. Each snapshot is the last value of
    the UTC day.

## Costs, hurdles, trials
- No money statistic was computed, because T3 did not run. For reference, a CARRY_KHL round trip costs 51/102/154 bp
  at 1x/2x/3x (`experiments/x_stakehedge_v1/FINDINGS.md`). The hurdles are cash at 1.13 bp/day and the stake bar at
  1.52 bp/day.
- Trials: T1 9, T2 10, T4 1 (frozen), plus 6 post hoc; `registry.program_trials()` is 9,786,976 after these rows.

## What it implies
- **Persistence:** the cleanest reference puts Kraken's discount in its perp price, not its index. That is H-FLOW, an
  arbitrage gap that competitors close. The 2026 compression is in that term (SD 32.5 -> 11.7). Expect the level gap
  to keep shrinking unless the short flow returns. Kraken redesigning its index would not remove it.
- **Coin selection:** the index's composition does not select the discount coins. Thin coins have a higher index
  bias, but their perps follow the index. Keep R275's trailing funding mean. No composition selector is proposed.
- **Radar:** keep the index-constituents page (`support.kraken.com/articles/index-constituents-eea`) and the MTF
  indices page on the ANNOUNCE watch list as context, since constituents change often. The pages that matter for the
  edge are on the flow side: Kraken's long/short positioning (KRAKENWHY's analytics), open interest and funding
  dispersion.

## Note added by the orchestrator (2026-12-23): the label "R895" is used twice
This lane's T2 carries the PREREG label R895 (forecasts F436 and F439, label `R895-T2`), registered inside R894's row.
The registry row R895 belongs to `experiments/x_shortcon_v1` (forecasts F460-F465, labels `R895-P1..P3`). Split the
forecast rows by their `path` column. The frozen PREREG keeps the label; LESSONS L140 records the rule.
