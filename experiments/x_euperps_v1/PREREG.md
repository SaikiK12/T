# PREREG: x_euperps_v1 (EU-regulated perp books as the next instance of CARRY_KHL)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R878
- **Owner (single writer):** EUPERPS (Kiro campaign, wave 12), branch `kiro/w12-euperps`
- **Date registered (UTC):** 2026-12-23

Method rows: M1263 (Bitstamp as the next CARRY_KHL, MENDELEEV2 K34, generalised to the EU family), M1277 (the
forward read), M1278 (the persistence-feature table). Forecasts F386-F391.

## Question
Does an EU-regulated perp book a French resident can open (Bitstamp by Robinhood; One Trading) carry a persistent
funding gap to Hyperliquid like Kraken's, large enough for R275's carry rule to net more than zero at 2x costs?
H-FAMILY: yes for Bitstamp. Falsified (MENDELEEV2) if the absolute mean gap is below 1 bp/day or the rule nets <= 0
at 2x.

## What was seen before this freeze (disclosure)
- T0 static facts (`t0_feasibility.json`, sources with URL, UTC and sha256).
- Row counts and first/last stamps of the new venues' funding history (`power.json` "counts"); no funding value was
  aggregated.
- During the feasibility probe of Bitstamp's history endpoint two responses were printed: six BTC/USD-PERP settlements
  of 2026-09-29 00:00..2026-09-30 16:00 (0.92, 0.42, 0.53, 0.63, 0, 0 bp per 8 h). No statistic was computed. They
  inform the forecasts F386-F387 (disclosed there).
- Kraken-minus-Hyperliquid funding on Bitstamp's coins (16 coins, 4,542 coin-days, 2025-12-19..2026-09-30) and
  R275's book on Kraken + Hyperliquid over those coins, for the power calibration only (venues already read by
  R508, R894, R895).
- Not seen: any One Trading funding value, any Bitstamp statistic, any row at or after 2026-10-01 of any venue.

## Universe
- **Bitstamp:** the 17 crypto perps of `api/v2/markets/` on 2026-12-23 (`market_type` PERPETUAL, `has_market_hours`
  false): BTC ETH SOL XRP DOGE ADA LINK HYPE SUI AVAX ENA TAO ASTER PAXG NEAR ZEC LIT, all listed on Hyperliquid.
  Seen rows exist for 14 (NEAR, ZEC, LIT have none before the cut). The 7 market-hours perps (EUR/USD, EWY, QQQ, gold,
  silver, Brent, WTI) are out: funding is not applied outside index publishing hours (trading information 1.5) and
  Hyperliquid has no matching perp for most.
- **One Trading:** the 10 crypto five-year dated futures with funding (BTC ETH XRP SOL LTC SUI TAO DOGE LINK ADA,
  `_USD_P`, rows from 2026-01-20) and, for the gap panel only, the closed EUR perps BTC/ETH/XRP_EUR_P before them
  (SOL_EUR_P has no rows). The book uses the USD contracts only (no EUR/USD jump in the price leg).
- **Coinbase EU:** no public funding history (the Coinbase Derivatives Exchange funding-rate REST needs API-key
  headers; no credentials are used). T0 only; out of T1 and T2.
- Survivor note: the universe is the venues' own lists on 2026-12-23; a contract delisted before then is missing.

## Data (rows < 2026-10-01 for T1; bounded at request time)
- Bitstamp: `funding_rate_history` in 30-day windows (`until_timestamp` < cut, limit 100), daily `ohlc` (`end` bound,
  open-time stamps, the last candle opens 2026-09-30 and closes at the cut). One Trading: `funding-rate/history`
  (`to` exclusive <= 2026-10-01, cursor pages; `mark_price` at each settlement gives the book's prices, 4-hour bars,
  volume set to 1 = a settlement happened). Folder `data/euperps_20261223/` (665 files, combined sha256
  `55e732664d66b1789497802af3084374a8504c8376174c55651451a283a2bd39`, `docs/provenance/euperps_20261223.json`).
- Hyperliquid and Kraken: `data/allvenue_funding/<venue>/funding|bars/<symbol>.parquet`, pyarrow filter
  `t < 1790812800000` at read time (the same rows as the panel; per-venue files are used because the book needs
  their daily bars).
- Units: funding in bp/day of notional = 1e4 x the sum of settlements in (day d - 1, day d] (lab.xfund.daily_funding);
  full days only (Bitstamp 3 settlements, One Trading 6, Hyperliquid and Kraken 24). D_V = venue minus Hyperliquid.

## Tests
**T1, gate 0 (seen rows, reported, decides nothing).** Per venue V in (Bitstamp, One Trading):
1. Gap: G = mean over days of the cross-coin mean of D_V, Newey-West t (lag 10) and day-cluster t; mean |D_V|; the
   absolute mean of the coin means; per coin mean, |mean|, AR(1) of daily D_V, mean run length of sign(D_V) (a NaN or
   an exact zero ends a run).
2. Kraken on the same coin-days (coin-days where D_V and D_K both exist): the same statistics of D_K.
3. R275's rule on [V, Hyperliquid]: lab.xfund_v3.Book lookback 14 days, threshold 5%/yr, exit below half, K =
   max(3, round(20 n / 111)) slots for n coins with both legs (111 = R508's Kraken universe), return-correlation
   guard 30 days >= 0.9; net = (gross - cost x legs) / (2K) at 7/14/21 bp per leg-side and at the venues' taker fees
   (fees only, no impact: Bitstamp (1.5 + 4.5)/2 = 3.0 bp, One Trading tier 0 (20 + 4.5)/2 = 12.25 bp); NW t lag 10.
   Compared with cash 1.13 bp/day and the stake bar 1.52.
4. MENDELEEV2's falsifier, reported per venue: |G| < 1 bp/day (and the absolute mean of coin means < 1), or 2x net <= 0.
5. Label (Bitstamp): G before and from the retail launch 2026-04-09.

**T2, decisive (forward, Bitstamp only).** Window 2026-10-01 00:00 .. 2027-07-01 00:00 UTC (273 days), read once
from 2027-07-01 (Kraken and Hyperliquid rows 2026-10-01..2027-06-30 are reserved by R569 until 2027-06-30; this read
needs Hyperliquid's). Bitstamp keeps its full history (served back to 2025-02-21 in 30-day windows), so no recorder:
`python scripts/euperps_fetch.py forward` fetches the window with requests bounded before 2027-07-01 into
`data/euperps_fwd_20270701/`, then `python scripts/run_x_euperps.py read` applies the rule (it refuses to run before
2027-07-01 or twice). Universe: the 17 Bitstamp crypto perps (coins with forward rows). Same G and R275 book as T1.
- **Decision (`decide_t2`):** CONFIRMED if |G| >= 1 bp/day, |t_G| >= 2.5 (NW lag 10), sign(G) = sign of gate 0's G,
  and the book's 2x net > 0 with NW t >= 2.5; PARTIAL if the gap leg passes and the 2x net > 0 with t < 2.5, or the
  book passes without the gap leg; NULL otherwise, and NULL whenever the 1x net <= 0. 1x/2x/3x all reported.
- **If the venue stops serving the window** (HTTP errors, missing months): the read reports coverage, and a window
  with under 180 full Bitstamp days is INCONCLUSIVE, not NULL.
- **Power (`power.json`, before any Bitstamp statistic):** calibrated on Kraken - Hyperliquid on Bitstamp's coins,
  the daily cross-coin mean has a long-run sd of 2.47 bp/day, so MDE80 of G at |t| 2.5
  over 273 days is 0.50 bp/day (power about 1.0 at the falsifier 1 bp/day and at MENDELEEV2's
  expected 1.5). R275's book on Kraken + Hyperliquid, K 3, has a 2x-net long-run sd of
  5.03 bp/day: MDE80 at t 2.5 over 259 scored days is
  1.04 bp/day. If gate 0 shows Bitstamp's noise twice Kraken's, these
  double (reported in FINDINGS); T2 stays a test while the MDE is under 1.5 bp/day.

**T3, label (descriptive, no decision).** For Kraken (cited from R508, R894, R895), OKX Europe X-Perps (cited from
R443's FINDINGS, not recomputed), Bitstamp and One Trading: funding formula, interest floor, clamp/cap, interval,
index composition, client segmentation, book depth proxy (median daily traded USD from Bitstamp's candles; One Trading
not measured), next to the gap's persistence (mean sign-run, AR(1)) from T1. Facts read from the settlements: share of
exact zeros, modal rate and its share, 1st/99th percentiles.

## Trials
6: T1 gap and book for Bitstamp and One Trading (4), the T1 retail-launch label (1), T2 (1). T3 is a table.

## Frozen inputs (sha256)
| File | sha256 |
|---|---|
| `scripts/run_x_euperps.py` | `d195e831c07d97cb37af5c3f016c4ea42cd73958bf22e6b3ebdb57ef355c6e1b` |
| `scripts/euperps_fetch.py` | `cbeeb228be85f95edd8a27c75a6d57c48810a1224a376bd9a464f2300f6f52c8` |
| `tests/test_x_euperps.py` | `8f225edf06c9f305d40f59d0d0e008a02df6e6d62208b6080579e638717fe367` |
| `experiments/x_euperps_v1/power.json` | `753d0640682cd222ff8bbf29cb468d4213b899c0c0375a2ac9f1d5367ef5fca6` |
| `experiments/x_euperps_v1/t0_feasibility.json` | `bd59e255b9411b248f0cbb166df5713db09d1024aacfaf2bb8d795f35fd5ee4e` |
| `docs/provenance/euperps_20261223.json` | `e08cea117469bda2ce2045992827d129a31980827bc4b9f40cc6abe6d285d995` |
| `lab/xfund.py` | `d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d` |
| `lab/xfund_v2.py` | `fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd` |
| `lab/xfund_v3.py` | `8394f03d49bcb439c7f723029622c1021a8088819347dd00f90f2e8085ae1624` |
| `lab/stats.py` | `bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34` |
| `lab/power.py` | `e5f82105cb3d5de6f6f46cd2356091715cdbdff94199a937accd3998006ab1a3` |
| `lab/prereg.py` | `3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508` |

## Not checked
- Bitstamp's clamp and cap (pages behind an Incapsula wall for scripts; the formula is read from the settlements in T3).
- Execution: no Bitstamp or One Trading book was read (live books are rows after the cut); costs at 1x/2x/3x are
  assumptions; the venue-fee run ignores impact.
- Whether a French resident can open Bitstamp's perps: the launch blog says EU retail; One Trading's Countries API says
  France is allowed for DATED_FUTURE; Coinbase's blog names France. No register checked.
