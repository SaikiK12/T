# PREREG: x_indexgap_v1, is Kraken's funding discount its index sitting above the global price (H-INDEX) or its perp trading below it (H-FLOW)?

Freeze with `lab.prereg.freeze()` before running anything that reads a global reference price G next to Kraken's
index. After that this file is never edited.

- **Registry id:** R894
- **Owner (single writer):** Kiro unit INDEXGAP, branch `kiro/w8-indexgap`
- **Date registered (UTC):** 2026-12-23

Rounds: R894 (T1, decisive), R895 (T2), R896 (T4, descriptive), R897 (T3, only if it runs). Method rows M1104 (T1),
M1105 (T2), M1106 (T3), M1107 (T4). Forecasts F378, F379, F436 (resolved by F437, F438, F439). Seen data only: every
row read is before 2026-10-01 (Kraken and Hyperliquid reserved from that date by R569), filtered at read time.

## Question
Kraken's funding is the premium of the perp's impact mid over Kraken's own real-time index (`lab/funding_math.py`
`kraken_rate`: hourly rate = premium / 8, no interest term). A persistent negative premium pays Kraken longs and is
the level part of CARRY_KHL (SIZING R871). Two sources look the same in funding data:
- H-FLOW: Kraken's perp trades below the global price (captive or inventory-driven shorts);
- H-INDEX: Kraken's index sits above the global price while the perp tracks it (an index design artifact).

## Identity, units and signs
On a common timestamp, `ln(mark/index) = ln(mark/G) - ln(index/G)`. In bp:
- **P** = Kraken's funding premium of the day = 8 x 1e4 x (mean of the day's hourly `rate_per_hour`), days with at
  least 20 hourly rates (funding per day = 3 P; P < 0 pays longs);
- **c** = -1e4 ln(index/G): the **index term** (c < 0 when the index sits above G);
- **f** = P - c: the **perp (flow) term**, the impact-mid premium over G;
- sensitivity: p = 1e4 ln(mark/index) and a = 1e4 ln(mark/G) from Kraken's charts `mark` (p = a + c exactly).
- Snapshot: the close of the 23:00 UTC 1h candle (Kraken index = charts v1 tick type `spot`, mark) against the daily
  close of the same UTC day of G. G is multiplied by the power of 10 that best aligns it (`lab.indexgap.pow10_factor`;
  HL kPEPE = 1000 PEPE).
- **G references (both required):**
  - **BN**: Binance spot `<KEY>USDT` daily close x Kraken spot USDT/USD daily close (`USDTZUSD`);
  - **HL**: Hyperliquid perp daily close (USDC) x Kraken spot USDC/USD daily close (`USDCUSD`).
- Filters fixed now: a coin is dropped for a G if |median ln(index/G)| > 200 bp after the factor (identity failure);
  a snapshot is dropped if |ln(index/G)| > 500 bp; a coin needs >= 150 common days, a coin-month >= 15.

## Power (run before this file was written: `scripts/run_x_indexgap.py power` -> `power.json`; no G was read)
- 111 CARRY_KHL contracts (`experiments/xfund_eea_v1/symbols.csv`), 6,912 hourly index and mark candles each,
  2025-12-17..2026-09-30. **106 coins** have >= 150 daily snapshots and Kraken funding.
- Cross-coin SD of the coin-mean funding 9.70 bp/day (premium 3.23 bp); mean -0.27 bp/day. 628 discount coin-months
  (Kraken's monthly mean funding < 0, >= 15 snapshot days).
- **Second-source check of the mark (Kraken's own funding):** the coin-mean mark premium (3 x p, -9.48 bp/day on
  average) does not track the coin-mean funding (-0.27): cross-coin corr -0.12 on all 106 coins, but 0.97 on the 53
  coins with the lower snapshot noise. On thin coins (NEIRO, BRETT, SYRUP, BIO) the mark sits 40-60 bp/day below the
  index while funding is positive. The mark is therefore not the funding premium on thin coins, and **the primary
  premium is P from the funding panel**; the mark-based split is a sensitivity only.
- var_share S = Cov(P, c)/Var(P) is the OLS slope of c on P across coins. With c = S P + e and sd(e) = k sd(P),
  SE(S) ~ k / sqrt(N - 2): **k = 1 (planning case): SE 0.098, MDE80 (two-sided 5%) 0.27**; k = 0.5: 0.14; k = 2:
  0.55. The test can tell S = 0.5 from S = 0 or 1 if k <= 1; if k = 2 it cannot, and the verdict is MIXED by rule.

## T1 (R894, decisive): the index share of Kraken's coin-mean premium
- **Primary statistic:** S_G = var_share(P_bar_i, c_bar_i) across coins i (coin means over the coin's common days),
  for G = BN and G = HL. 95% percentile CI from 2,000 coin-bootstrap resamples (seed 894).
- **Verdict:** INDEX if S >= 0.5 under both G and both CI lower bounds > 0; FLOW if both CI upper bounds < 0.5;
  MIXED otherwise.
- Secondary (reported, no verdict): the level share on discount coin-months, mean(c)/mean(P) over the discount
  coin-months (coin-cluster bootstrap CI); the mark-based S (p instead of P); S on the coins common to both G; the
  cross-coin correlation of c_bar under BN and HL; the hourly HL split 2026-06..09 (mark-based, `tail_evt` 1h).
- **Classification of each discount coin-month** (Kraken's monthly mean funding < 0, i.e. P_month < 0): index-driven
  if c_month / P_month >= 0.5, flow-driven otherwise (`lab.indexgap.classify`), for each G; the BN/HL agreement rate
  is reported. A mark-based class is reported as a sensitivity.
- Trials: 2 primary (BN, HL) + 7 secondary = 9.

## T2 (R895): index bias against index composition
- Index bias b_i = -c_bar_i (bp, > 0 when the index sits above G). Composition from Kraken's index-constituents
  page (`support.kraken.com/articles/index-constituents-eea`, Wayback 2026-07-18, inside the window; coins missing
  there from the 2025-10-08 derivatives page): n_const (number of exchanges), usd_fiat_share (share of Bitstamp,
  Coinbase, Gemini, Itbit, Kraken, Lmax, Bullish), has_kraken, has_binance; thin-coin proxy log10 of the median daily
  USD volume of the Kraken perp (`data/kraken_impact_20261223/candles`). Weights are not published per asset.
- OLS with HC1 SEs per G; Holm over the 5 variables using the larger of the two G p-values. A variable **passes** if
  its Holm p < 0.05 and its sign agrees under both G. Spearman of b on n_const reported. Trials 10.

## T3 (R897, money): only if S >= 0.5 under both G
Monthly, long Kraken / short HL on the 20 coins with the largest trailing-month index bias (G = BN) against R275's
trailing 14-day mean (the 20 most negative Kraken-minus-HL funding means), equal weight, net of 51/102/154 bp round
trips at 1x/2x/3x per changed name, month-clustered t; persistence by class (does a discount coin-month of each class
stay a discount the next month). If T1 gives S < 0.5 under either G, T3 is not run and R897 is not registered.

## T4 (R896, descriptive)
By month 2025-12..2026-09 and G: cross-coin mean and SD of funding (3P), index term (3c) and flow term (3f), in
bp/day, on all coins and on the month's discount coins; S by month. Dated Kraken index methodology changes from the
pages in `data/index_gap_20261223/docs` (constituent counts 2025-10-08 vs 2026-07-18 vs live; the Kraken MTF index
family registered under the UK Benchmarks Regime from 2026-02-02). Trials 1.

## Forecasts (before the run)
- F378: T1 verdict INDEX, p = 0.25.
- F379: T1 verdict FLOW, p = 0.40.
- F436: T2 has at least one passing composition variable, p = 0.30.

## What is not done
No reserved row is read. Costs of a selector are reported only if T3 runs. Kraken's per-asset index weights are not
published, so the weight of Kraken spot is proxied by has_kraken and 1/n_const.
