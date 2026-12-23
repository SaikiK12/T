# PREREG: x_attention_v1, investor attention from Wikipedia pageviews (Liu-Tsyvinski with an unrevised input)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R863
- **Owner (single writer):** Kiro unit ATTENTION, branch `kiro/w7-attention`
- **Date registered (UTC):** 2026-12-23

Method rows: M937 (Wikipedia attention, ATLAS-T, the row this lane tests), M092 (blocked on Google Trends; only its
input note changes), new rows M1115 (attention long/flat perp book on BTC/ETH), M1116 (4-8 week attention reversal),
M1117 (cross-sectional abnormal attention, week fixed effects), M1118 (multi-language attention, BTC/ETH). One round,
R863, covers every test below. Gate-0 screen on seen prices with a predictor no lab lane has used.

## Question
Does weekly abnormal growth of English-Wikipedia pageviews of a coin's article predict (a) the coin's next-week return
with a positive sign (Liu-Tsyvinski 2021) and (b) a negative return over weeks 4 to 8 (attention-driven buying that
reverses, Barber-Odean 2008, Da-Engelberg-Gao 2011), for BTC, ETH and a pooled panel of 19 coins; and does a long/flat
BTC/ETH perp book on its sign beat always-long after 2x costs and funding?

## What this builds on
- M092 (`registry/methods.csv:93`) is BLOCKED because Google Trends re-scales every download (no vintage). ATLAS-T
  (`docs/reviews/method_atlas_traders_20261223.md`, card `research/intake/method_atlas_traders_20261223/SRC1223T-12.md`)
  proposed Wikipedia pageviews in its place (M937) with an assumed MDE of 1.2% per week on 450 pooled weeks.
  Liu-Tsyvinski's attention tables were not read (no PDF tool on this host; ATLAS-T read pp. 2-3 and 8 only). The
  sign of their effect (positive, weekly) is taken from their abstract; its size is unknown to this lane.
- R800 `experiments/e_tsmom_long` supplies the prices and the trend comparator (`lab/e_tsmom.py`, BLEND_LF, unchanged).
- ATLAS-T found the crypto anomaly zoo failing 2026 replications (CTREND, small-cap). The expected result is NULL.

## Data (all price, kline and funding rows < 2026-10-01 and outside 2020, filtered at read time)
- **Attention (predictor):** `data/attention_wiki_20261223` (`scripts/attention_fetch.py`, fetched 2026-12-23
  03:40-03:43Z, provenance `docs/provenance/attention_wiki_20261223.json`). Wikimedia REST per-article pageviews,
  all-access, agent `user`, daily, 2015-07-01..2026-09-30 (no request reaches 2026-10-01); counts are not revised.
  For each coin the English series is the sum over the canonical article and its namespace-0 redirects (redirects
  carry the former titles after page moves: XRP's views sat 87% on "Ripple (payment protocol)"). Titles resolved
  2026-12-23 03:40Z by the MediaWiki API: `titles.json` sha256 `eafaadb80df791d223a46cadb1262d13842765070e8e0e86ce3b5c8db78339f6`;
  `views_daily.csv.gz` sha256 `592f74f96b130e68799fc7477527fd433f9505ab5f1ddf64953b6f32a0dc59ea` (330,605 rows,
  208 titles, 205 HTTP 200, 3 HTTP 404 redirects without views).
- **Coins (fixed here):** R800's e_longhist universe minus VET (no English article): BTC "Bitcoin", ETH "Ethereum",
  BNB "Binance", XRP "XRP Ledger", ADA "Cardano (blockchain platform)", DOGE "Dogecoin", TRX "Tron (blockchain)",
  LINK "Chainlink (blockchain oracle)", BCH "Bitcoin Cash", XLM "Stellar (payment network)", LTC "Litecoin",
  HBAR "Hedera (distributed ledger)", ETC "Ethereum Classic", ATOM "Cosmos (network)", ALGO "Algorand",
  XTZ "Tezos", NEO "NEO (blockchain)", ZEC "Zcash", DASH "Dash (cryptocurrency)", each with its redirects.
  ATOM's article starts 2026-04-10, so it has no eligible week (power.json). Secondary multi-language series (BTC, ETH
  only): English sum plus the de, fr, es, ja, ru and zh main articles (langlinks).
- **Spot prices (regressions):** `data/e_longhist` (R800; `docs/provenance/e_longhist.json`, combined sha256
  `f459589f...`): BTC Bitstamp BTC/USD, ETH Coinbase ETH-USD, alts Binance spot USDT, daily UTC closes. Read filter
  `day < 2020-01-01` or `2021-01-01 <= day < 2026-10-01`: 2020 (reserved, `docs/GATES.md`) and every row from
  2026-10-01 are never loaded.
- **Perp prices (book):** `data/klines_1h` BTCUSDT and ETHUSDT (Binance USD-M hourly), `t` in [2021-01-01,
  2026-10-01) as a read filter; the daily close is the close of the 23:00 UTC bar.
- **Funding (book):** `data/allvenue_funding/panel_funding_hourly.parquet`, venue `binance`, assets BTCUSDT/ETHUSDT,
  guard `ref`, hours in [2021-01-01, 2026-10-01) as a read filter; daily sum of `rate_per_hour` (+ = longs pay).
- **Second-source check (run inside the read, reported before any verdict):** weekly log returns of the Binance perp
  closes against e_longhist (Bitstamp BTC, Coinbase ETH) 2021-2026: correlation and mean absolute difference. The
  pageview counts have no independent second source checked by this lane (said plainly in FINDINGS).

## Feature lineage and point-in-time availability
| Feature | Definition | Available at decision? |
|---|---|---|
| V[s] | views of the coin's article set summed over Monday..Sunday week s (UTC; days without data = 0; partial weeks dropped) | Sunday's count is published within about a day; the decision waits one day |
| A[s] | ln V[s] - ln(mean of V over the 8 previous weeks); NaN unless each of the 9 weeks has >= 100 views | yes |
| z[s] | (A[s] - expanding mean of A up to s) / expanding sd (ddof 1), the coin's own history, >= 26 values, clipped to +-4 | yes, no future value enters |
| r1[s] | ln C[s+8d] - ln C[s+1d]: close of the Monday after s to the next Monday's close | target |
| rrev[s] | ln C[s+57d] - ln C[s+22d]: weeks 4..8 after the start | target |
Code: `lab/attention.py` sha256 `b53b76919e6fa00369b745f96fdb05c37b34966a9421ad537a252ad69719fc79` (9 KATs in
`tests/test_x_attention.py`); runner `scripts/run_x_attention.py`, committed with this freeze. A target with a
missing close (2020, before listing, after 2026-09-30) is NaN, never filled.

## Tests (10 trials; lane Bonferroni bar |t| 2.81, two-sided 5%)
Primary:
- **H1a / H1b** (BTC / ETH time series): OLS r1 = a + b z, Newey-West lag 4. SUPPORTED if b > 0 and t >= 2.0;
  REVERSED if t <= -2.0; else NULL.
- **H1c** (pooled panel, all coins): pooled OLS r1 = a + b z, CR1 standard errors clustered by week. Same rule.
- **H2a / H2b / H2c** (reversal): the same three regressions on rrev; H2a/H2b Newey-West lag 8, H2c Driscoll-Kraay
  (week score sums, Bartlett lag 8, because the 5-week targets overlap). SUPPORTED if b < 0 and t <= -2.0;
  REVERSED if t >= 2.0.
- **H3** (book, M1115): for BTC and ETH separately, long 1x notional on the perp from the close of Monday s+1d to the
  next Monday's close when z[s] > 0, flat otherwise; booked daily with `lab.e_tsmom.book` (daily rebalancing to the
  target weight, one-way cost on turnover, funding paid by longs), costs 6/12/18 bp per side (1x/2x/3x), on
  2021-05-01..2026-09-30. The BTC+ETH book is the equal-weight mean of the two coin books. Comparators on the same
  days, prices, costs and funding: always-long 1x, and R800's trend rule (BLEND_LF, vol target 40%, delay 2) per coin.
  SUPPORTED if, at 2x costs, the BTC+ETH attention book's Newey-West (lag 10) alpha on the always-long book has
  t >= 2.0 AND its net mean exceeds cash (1.13 bp/day).
Secondary (counted in the 10 trials, never a pass on their own):
- **S1** (M1117): H1c after demeaning r1 and z by week (week fixed effects; weeks with >= 3 coins), clustered by week.
- **S2a / S2b** (M1118): H1a / H1b with z built from the multi-language series.
Descriptive (no trials): H1a/b/c and H2c on 2015-07..2019-12 and 2021-01..2026-09 separately; 2026 alone; H1c with
Driscoll-Kraay lag 4; book profiles per coin at 1x/2x/3x; a spot version of the attention and always-long books on
2015-07..2019-12 (e_longhist, 12/24/36 bp per side, no funding).

**Owner profile (every book):** mean bp/day, annualised Sharpe, max drawdown, skew of monthly returns, share of the
sum of positive months earned in the best 10% of months, total without those months, worst month.

## Decision rule
- Lane PASS0 (gate 0 only) if at least one of H1a/H1b/H1c is SUPPORTED with |t| >= 2.81 AND H3 is SUPPORTED. PARTIAL
  if any primary test or H3 is SUPPORTED without that. NULL0 otherwise. A PASS0 earns a written forward proposal (a
  frozen forward lane with a read date), not money. REVERSED results are recorded as such.
- Read against `registry.program_trials()` (9,786,715 at this freeze): no result here clears a program-level bar.

## Power (computed before this freeze from pageviews and the `day` column of price files only; `power.json`)
- Eligible weeks with a 1-week target: BTC 499, ETH 487, panel 6,237 coin-weeks (mean 14.4 coins per week);
  reversal targets: panel 6,035.
- Within-week correlation of z across coins 0.42 (measured); residual return correlation 0.6 (assumed); design
  effect 4.38. Weekly return sd assumed 10% BTC, 13% ETH, 15% per coin (no return statistic was computed).
- MDE (80% power, two-sided 5%) of the slope per 1 sd of z: H1a 1.25% per week (2.09% if BTC's sd is LT's 16.6%),
  H1b 1.65%, H1c 1.11%; reversal (5-week sum, overlap inflation 2.79 from z's autocorrelation 0.66/0.41/0.25/0.11):
  H2a 4.7%, H2b 6.2%, H2c 4.2%.
- H3: alpha MDE about 10.4 bp/day on 1,979 days (residual sd half of an assumed 3.3% daily sd). The hurdle is
  1.13 bp/day, so **H3 is a futility screen**: it can only catch an effect 9 times the cash rate; a NULL on H3 does not
  show the book is worthless, and a pass would be suspicious.

## Forecasts (written before the run)
F408 (H1c SUPPORTED) p 0.15; F409 (H2c SUPPORTED) p 0.10; F410 (H3 SUPPORTED) p 0.05. Resolved by F411-F413.

## What is not done
No forward lane, no reserved sample (2020 and all venue rows from 2026-10-01 are never loaded), no Google Trends,
no Twitter counts, no intraday timing, no short side, no leverage above 1x notional.
