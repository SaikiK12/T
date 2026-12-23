# PREREG: x_shortcon_v1, is Kraken's discount paid by EU-regulated shorts with nowhere else to go (H-SHORT)?

Freeze with `lab.prereg.freeze()` before running anything that relates funding gaps, flow terms or positioning to
short access. After that this file is never edited.

- **Registry id:** R895
- **Owner (single writer):** Kiro unit SHORTCON, branch `kiro/w10-shortcon`
- **Date registered (UTC):** 2026-12-23

Method rows: M1214 (P1 cross-section, MENDELEEV's candidate K07), M1215 (P2 events: new EU-regulated short venue),
M1216 (P3 positioning), M1217 (P4 compression by short-access group; radar alarm). Seen data only (rows before
2026-10-01, filtered at read time); no reserved sample is read, pass or fail. Sub-tests P1-P4 are labels inside the
one registry row R895 (one row per lane); R896-R899 stay unused.

## Question
Across Kraken's CARRY_KHL perps, 2026-01..09: is the Kraken-minus-Hyperliquid funding discount larger on coins whose
only EU-regulated short is Kraken's perp, and does it shrink when a coin gets a second EU-regulated short venue?

## Units and sign
- D = Kraken minus Hyperliquid funding paid by longs, bp/day of notional (1e4 x sum of a UTC day's hourly rates;
  days with >= 20 hourly rows; coin-months with >= 15 days). D < 0 is Kraken's discount; CARRY_KHL (long Kraken,
  short HL) earns -D. H-SHORT predicts a negative coefficient on `only_k` and a positive one on `N`.
- **Primary D is winsorized:** each daily D is clipped at the pooled 1st and 99th percentiles of all coin-days
  2026-01..09 (computed in code from D alone: -87.76 and +159.20 bp/day). Raw D is a reported robustness cell.
- f_BN = INDEXGAP's flow term (P - c with G = Binance spot x USDT/USD), coin-month means from
  `experiments/x_indexgap_v1/results/coin_month.csv` (R894; INDEXGAP's units: daily funding / 3, bp). Negative =
  Kraken's perp below world spot. H-SHORT predicts a negative coefficient on `only_k`.
- lsr = log(Kraken long accounts / short accounts), coin-month mean of R862's daily values = log(average short
  position / average long position). H-SHORT predicts a positive coefficient on `only_k`.

## Treatment: EU-reachable regulated short venues other than Kraken's perp (per coin and month)
Built by `scripts/run_x_shortcon.py treat` from static facts (no market row). A venue counts in month m when it is
available on or before the month's 15th.
- **km, Kraken spot margin short:** AssetPairs `leverage_sell` non-empty on any pair of the base, in the latest full
  snapshot (>= 500 pairs) on or before the 15th: Wayback 2025-11-13 (months 01-05), 2026-06-12 (06-07),
  2026-07-25 (08-09). Kraken's page "Client eligibility for margin trading services" (updated 2026-12-14) says margin
  is available to most verified clients outside the US, UK, Canada and Australia, so EEA clients are eligible;
  "Margin conversions for EEA clients" (2026-12-11, after the window) keeps EEA margin on USD and EUR pairs only.
- **ox, OKX Europe X-Perp:** first daily bar of the contract in `data/allvenue_funding/okx_xperp/bars` (read with a
  `t < 2026-10-01` filter; first bars run from 2026-03-31 to 2026-09-30, a few days before each contract's suffix
  date minus five years). Used by the other session's R430, R441-R443 and R515; not touched.
- **ot, One Trading perps:** ADA, BTC, DOGE, ETH, LINK, SOL, SUI, TAO, XRP (R566's PREREG,
  `experiments/eu_carry_v1/PREREG.md:15,45`: rates from 2026-01-20, eight coins in January), counted from 2026-02.
- **cme, CME futures:** BTC 2017-12-17, ETH 2021-02-08, SOL 2025-03-17, XRP 2025-05-19, ADA/LINK/XLM 2026-02-09 (CME
  press release 2026-01-15, Wayback copy hashed in `data/short_con_20261223/fetch_log.jsonl`).
- N = km + ox + ot + cme; `only_k` = 1 when N = 0; `no_km` = 1 - km (M1214's own rule).
- Robustness only: Bitstamp perps (24 markets in the live list of 2026-12-23, no listing dates) added to N.
- Distribution (`power.json`, `treatment.csv`): 107 coins with D, 961 coin-months; `only_k` on 25 coins in
  January-May, 21 in June-July, 16 in August, 11 in September; 11 coins are `only_k` in every month; 25 coins lack a
  Kraken margin short. corr(only_k, log volume) across coins -0.53.
- Not measured (attenuates any effect): crypto CFDs at EU brokers, Gemini/Coinbase/Crypto.com EU derivatives,
  Deribit, Bitpanda products, and short ETPs.

## Data (all filtered at read time)
- `data/allvenue_funding/panel_funding_hourly.parquet`: pyarrow filters hour in [2025-12-01, 2026-10-01), venue
  kraken / hyperliquid (main dex: symbol without ':'), guard == "pass".
- `data/hedge_demand_20261223/panel_day.csv.gz` (R862, days 2026-01-01..2026-09-29): Kraken perp volume (USD), log
  listing age, unlock pressure x_fwd90 (0 with a no-map dummy where R862 kept no unlock map), long and short accounts.
- `data/kraken_analytics_20261222/universe.csv` (symbol -> asset, Kraken listing time).
- `data/short_con_20261223` (new; `docs/provenance/short_con_20261223.json`): AssetPairs live and 9 Wayback
  captures (6 full), the four Kraken margin/EEA pages, Bitstamp markets, CME pages; URL, UTC and sha256 per request.
- The brief's 2025-12 month is dropped: R862's controls start on 2026-01-01 (INDEXGAP's f also starts 2026-01).

## Controls (every cell unless stated)
`log_vol` (log mean daily Kraken perp volume, R894's thin-coin proxy), `log_age`, `unlock`, `no_unlock`, `hl_native`
(HYPE). Month fixed effects. Coin-clustered CR1 covariance.

## Power (run before this file: `scripts/run_x_shortcon.py power` -> `power.json`)
Outcome-only and treatment-only dispersions at the coin level (no regression of an outcome on short access):
MDE80 = (1.96 + 0.84) x sd(coin-mean outcome | controls) / (sd(coin-mean treatment | controls) x sqrt(coins)).
| outcome | coins | sd resid | MDE80 only_k | MDE80 N (per venue) | MDE80 no_km |
|---|---|---|---|---|---|
| D winsorized, bp/day | 107 | 6.31 | **5.44** | 3.70 | 4.97 |
| D raw, bp/day | 107 | 9.73 | 8.39 | 5.70 | 7.67 |
| f_BN (INDEXGAP units) | 92 | 3.92 | 3.76 | 2.44 | 3.40 |
| lsr, log points | 107 | 0.37 | 0.32 | 0.21 | 0.29 |
- Power of the P1 primary: 0.18 at 2 bp/day (an effect worth a selector, above the stake bar of 1.52), 0.54 at
  4 bp/day, 0.91 at one cross-coin SD of D (6.45 bp/day). **P1 can only decide the strong form of H-SHORT (short
  access as the main driver of the cross-coin discount); at 2 bp/day it is descriptive.**
- P2: 66 usable X-Perp listings on coins Kraken listed >= 60 days earlier with >= 30 days of D on each side
  (months 03: 1, 04: 9, 05: 8, 06: 6, 07: 15, 08: 25, 09: 2). SD of the DiD on 400 random (coin, date) pairs
  12.8 bp/day, MDE80 of the mean DiD 4.4 bp/day if events were independent.

## Disclosure (what was seen before the freeze)
- An outcome-only tail check (not saved; no treatment variable) printed the quantiles of daily D (1%: -87.8,
  99%: +159.2, 0.1%: -381, 99.9%: +598), the SD of random 60-day changes (raw 25.1, winsorized 13.3) and the names of
  the five highest and eight lowest coin means of raw D (NEIRO +76.6, PONS +35.1, ZK +21.0, BRETT +19.8,
  CHILLGUY +19.2; TRB -19.3, KAITO -14.0, CFX -13.9, MELANIA -11.9, SUPER -11.7, TURBO -10.1, CAKE -8.8,
  MEW -8.8). The author also knew the treatment list, so four of the top five and four of the bottom eight are
  known to be `only_k` coins. Winsorizing was chosen for the variance cut above (an outcome-only criterion), but it
  trims NEIRO's positive spikes; raw D is therefore reported and a SUPPORTED P1 whose raw-D cell has t > -1 will be
  called fragile in FINDINGS.
- A dry run with treatment paths permuted across coins (output discarded) checked the run code end to end.

## Tests and frozen decision rules
- **P1 (decisive, M1214).** Pooled coin-month OLS, month FE, controls, coin-clustered CR1; cells D~only_k (primary),
  D~N, f_BN~only_k, f_BN~N, Holm over the four. Fama-MacBeth by month (unstandardized, same controls) for D~only_k and
  f_BN~only_k.
  - **SUPPORTED** if D~only_k has b < 0 with cluster t <= -2.0, its Fama-MacBeth t <= -2.0, and f_BN~only_k has
    b < 0 with t <= -1.645. **REVERSED** if D~only_k has t >= +2.0. **NULL** otherwise.
  - M1214's own falsification rule (MENDELEEV): D~no_km must have b < 0 with t <= -2.0, else M1214 is falsified as
    written.
  - Robustness, reported, not deciding: N with Bitstamp, only_k with Bitstamp, no controls, without BTC/ETH, Kraken
    level alone and HL level alone (which leg moves), f with G = HL, within-coin (coin + month FE) slope on N, raw D.
- **P2 (events, M1215).** Each OKX Europe X-Perp listing on a coin Kraken listed >= 60 days before: change in mean
  daily D (winsorized), [t0, t0+60) minus [t0-60, t0), >= 30 days on each side, minus the mean change of the five
  nearest coins by log Kraken volume over the 30 days before t0, excluding coins with their own X-Perp listing within
  60 days. Mean DiD with listing-week clusters; placebo: 300 draws moving every event to a random date of the same
  coin more than 60 days from its listing (controls rematched) -> one-sided p.
  - **SUPPORTED** if mean DiD > 0 with t >= 2.0 and placebo p < 0.05; **REVERSED** if t <= -2.0; **NULL** otherwise.
  - Reported: the subgroup whose coin was `only_k` the month before (first regulated alternative); Kraken margin
    additions between full snapshots (event at the interval midpoint; dates blurred, descriptive).
- **P3 (positioning, M1216).** lsr ~ only_k (and ~ N) + controls, month FE, coin clusters. **SUPPORTED** if the
  only_k coefficient has t >= 2.0; **REVERSED** if t <= -2.0; **NULL** otherwise.
- **P4 (descriptive, M1217).** Monthly mean and cross-coin SD of D by group fixed at its January state (only_k in
  2026-01 or not), January vs September.
- **Lane verdict (R895 row):** CONFIRMED if P1 and P2 are SUPPORTED; PARTIAL if exactly one is SUPPORTED and neither
  is REVERSED; NULL otherwise (a REVERSED test is named in the notes). Gate 0 on seen data at most: no money statistic.

## Null
- P1, P3: b = 0 (cluster t, normal reference); Fama-MacBeth t over 9 months. P2: week-clustered t and the placebo
  distribution. No reserved data.

## Multiplicity
- Trials in this lane: 22 = P1 4 + Fama-MacBeth 2 + M1214 rule 1 + robustness 9 + P2 3 + P3 2 + P4 1. Program trials
  before this lane: 9,786,978 (`registry.program_trials()`). Nothing here is a money pass; the lane can only support
  or weaken H-SHORT as an input for a forward selector.

## Forecast (outside view, written after power and before the freeze)
- Prior that H-SHORT drives the cross-coin discount (strong form) 0.25: MENDELEEV's segmentation row passes 33% of
  its tests, but SEGMENT found no EU-hours effect, KRAKENWHY saw accounts follow funding, and the tail check above
  shows `only_k` coins on both sides of zero. Power about 0.5 at plausible strong effects.
- F460: P1 SUPPORTED, p 0.12 (0.25 x 0.45 + 0.75 x 0.01).
- F461: P2 SUPPORTED, p 0.12.
- F462: P3 SUPPORTED, p 0.15.
- Resolutions use F463 (P1), F464 (P2), F465 (P3).

## What a result changes
- SUPPORTED: CARRY_KHL's payers are regulated shorts with no alternative; the edge lasts while regulated short supply
  stays thin; an ex ante selector (`only_k` or low N) and a radar alarm on new EU-regulated short venues for held
  coins (OKX X-Perp listings, Kraken margin additions) go to a forward lane after R569's reserve (2027-06-30).
- NULL/REVERSED: short access is not why Kraken pays; the 2026 compression is not regulated short supply arriving;
  keep R275's trailing 14-day mean as the selector; an X-Perp listing is not an exit signal.

## Implementation
- `scripts/run_x_shortcon.py run` verifies this file's sha256 first, refuses a second read
  (`results/.read_started`), and writes `results/summary.json`, `coin_month.csv`, `events.csv`.
- Input sha256 at freeze: `scripts/run_x_shortcon.py` e5eaba8ff08559ff6355ae1f285d2f4719c57c14b93888c127f7ce2f1617092d,
  `scripts/shortcon_fetch.py` a0a225f8258a0cf4db84ef15092d848a0dc2180cda1cd95fee0de27e5aa05757,
  `scripts/kraken_who_pays.py` 81b5698ab6b1c7e1dce4b49ead1c1a50507782b9e8e583e932c7fb11592a6608,
  `lab/prereg.py` 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508,
  `data/short_con_20261223/kraken_margin_pairs.csv` 6889299e584dc14045863e68039f3918e94b119ba8a7af6f5b98652101a2978a,
  `data/short_con_20261223/raw/bitstamp_markets.json` 6fcefa7887908fd7c7884d9e5467eb29a00839f52c605580d510d8d07b1f3c4f,
  `data/allvenue_funding/okx_xperp/contracts.csv` 402ed4c6a31bcd6a86c6a45234b27be38f6791adf377c6d29e574400e2242cbb,
  `data/hedge_demand_20261223/panel_day.csv.gz` 706556a1081c04cdcf97b1d4502d5cd9ae0a9968350bf7884d600201d21d172d,
  `data/kraken_analytics_20261222/universe.csv` d6bb345884f78facbbefc74882f79c091dd433887a66dc9515ceca0db0939e68,
  `experiments/x_indexgap_v1/results/coin_month.csv` d0cdd3fcfe505bcc0b4d855e119f68d53de7d64a6df502805a68152383a9b275,
  `experiments/x_shortcon_v1/power.json` 02cd2ac30a43e13222d45132bc7055dbf2dd73f22e0035a87a0dfbce4940b27a,
  `experiments/x_shortcon_v1/treatment.csv` 51216f4aa294e8b18991b3494a80208247a3013a7a640a3fd0c16160ddce89b1;
  data folder combined sha256 951ef902b48d71848a2427fd1ad4bb3f7e7cdf2fbe13c14c9d9a90f147a921b1.
