# Audit of the Deribit hourly flow data (BTC, ETH), 2026-12-02

Scope: `data/deribit_trades/{BTC,ETH}/flow/*.parquet` (58 monthly files each, 2022-01 to 2026-10; 4.38M BTC rows, 3.31M ETH rows), read-only. Binance hourly klines in `data/klines_1h/`. All scripts and outputs are in `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room/audit_flow/` (`load.py` builds the combined parquet; `q1.py` to `q5.py`, `q3b.py`, `q4b.py`, `q4c.py`, `q5b.py` are the checks). Times are UTC.

## 1. Coverage

Script: `q1.py`, `q1b.py`. Grid = every hour from 2022-01-01 00:00 to 2026-10-31 23:00 (7296 hours in 2026). "Hours in year" is the full calendar year.

| coin | year | hours in year | grid hours | hours with rows | missing hours |
|---|---|---|---|---|---|
| BTC | 2022 | 8760 | 8760 | 8760 | 0 |
| BTC | 2023 | 8760 | 8760 | 8760 | 0 |
| BTC | 2024 | 8784 | 8784 | 8783 | 2024-04-06 03:00 |
| BTC | 2025 | 8760 | 8760 | 8760 | 0 |
| BTC | 2026 | 8760 | 7296 | 7293 | 2026-07-07 09:00, 2026-08-11 09:00, 2026-08-18 09:00 |
| ETH | 2022 | 8760 | 8760 | 8760 | 0 |
| ETH | 2023 | 8760 | 8760 | 8760 | 0 |
| ETH | 2024 | 8784 | 8784 | 8782 | 2024-04-06 03:00, 2024-08-19 08:00 |
| ETH | 2025 | 8760 | 8760 | 8760 | 0 |
| ETH | 2026 | 8760 | 7296 | 7293 | 2026-07-07 09:00, 2026-08-11 09:00, 2026-08-18 09:00 |

Longest gap: 1 hour for both coins (every gap is a single hour; first one 2024-04-06 03:00). All timestamps are on the hour. **2026-10 is complete** for both coins (744 of 744 hours).

## 2. Size: |sum of (buy - sell) x index_price| per hour vs Binance volume

Script: `q2.py`. Medians over hours with flow rows; Binance = hourly `quote_volume` (USDT) over the same year. Klines end 2026-09-30, so 2026 volume covers 6552 hours.

| coin | year | median |net| USD | p99 |net| USD | median Binance vol USD | ratio median |net| / volume |
|---|---|---|---|---|---|
| BTC | 2022 | 1.99M | 26.6M | 387M | 0.0051 |
| BTC | 2023 | 2.38M | 40.0M | 302M | 0.0079 |
| BTC | 2024 | 4.62M | 72.7M | 485M | 0.0095 |
| BTC | 2025 | 9.02M | 142.7M | 472M | 0.0191 |
| BTC | 2026 | 6.48M | 128.2M | 324M | 0.0200 |
| ETH | 2022 | 1.59M | 20.6M | 230M | 0.0069 |
| ETH | 2023 | 1.45M | 29.8M | 152M | 0.0096 |
| ETH | 2024 | 1.98M | 36.5M | 249M | 0.0080 |
| ETH | 2025 | 2.46M | 35.4M | 442M | 0.0056 |
| ETH | 2026 | 1.52M | 22.6M | 260M | 0.0058 |

The crude signed notional is 0.5% to 2% of hourly perp volume. Its share rose through 2025 for BTC. Restricting the volume median to matched hours changes it by less than 0.1%.

## 3. BTC index against Binance closes

Script: `q3.py`, `q3b.py`. Index = mean `index_price` over the hour's rows, in basis points of |index / close - 1|.

| year | same-t close (median / p99 bp) | previous-t close (median / p99 bp) |
|---|---|---|
| 2022 | 12.9 / 96.3 | 19.8 / 205.4 |
| 2023 | 9.4 / 73.5 | 13.2 / 144.9 |
| 2024 | 12.7 / 78.5 | 18.2 / 163.5 |
| 2025 | 10.6 / 64.7 | 15.3 / 141.3 |
| 2026 | 9.5 / 66.8 | 14.8 / 138.1 |

Offset scan, all years: close of candle t gives median 10.9 bp, candle t-1 gives 16.2 bp, candle t+1 gives 22.5 bp. Correlation of the index return at t with the perp return of candle t (close_t minus close_{t-1}) is 0.82, against 0.35 for candle t-1 and about 0.00 for candle t+1.

**The same-t close aligns better.** The flow row stamped t carries an index close to the price at t+1h. Use the candle's close, not its open, for that row. The residual of about 10 bp is spot-perp basis (signed median +3 bp), not timing, though this was not separated further.

## 4. Position completeness

Script: `q4b.py`, `q4c.py`. Instruments with a row in 2022-01-01 to 2022-01-03 and expiry after 2022-12-31: **zero for both coins**. The latest expiry seen in those three days is 2022-12-30 08:00.

Expiries seen in those three days (instrument counts, BTC / ETH). These are the expiries whose accumulated position from 2022-01 may be incomplete:

| expiry | BTC | ETH | expiry | BTC | ETH |
|---|---|---|---|---|---|
| 2022-01-01 | 10 | 12 | 2022-01-28 | 33 | 38 |
| 2022-01-02 | 14 | 18 | 2022-02-25 | 19 | 37 |
| 2022-01-03 | 15 | 24 | 2022-03-25 | 29 | 32 |
| 2022-01-04 | 16 | 22 | 2022-06-24 | 21 | 20 |
| 2022-01-05 | 16 | 24 | 2022-09-30 | 17 | 19 |
| 2022-01-07 | 29 | 25 | 2022-12-30 | 12 | 12 |
| 2022-01-14 | 29 | 27 | | | |
| 2022-01-21 | 22 | 25 | | | |

The first flow row of any expiry from 2023 onward is 2022-03-24 12:00 (BTC-31MAR23-150000-C) and 2022-03-24 08:00 (ETH). Flow rows are trades, not listings, so an instrument with no trade before that date is not proven unlisted. The bound is therefore: accumulated positions for expiries from 2023 are complete from 2022-03-24 at the earliest in this data; for the 2022 expiries above, positions are complete only from their own first row.

## 5. IV quality

Script: `q5.py`, `q5b.py`. Shares of all rows. No row has missing IV.

| coin | year | iv zero | iv > 300 |
|---|---|---|---|
| BTC | 2022 | 0.30% | 0.16% |
| BTC | 2023 | 0.21% | 0.08% |
| BTC | 2024 | 0.30% | 0.09% |
| BTC | 2025 | 0.30% | 0.09% |
| BTC | 2026 | 0.43% | 0.10% |
| ETH | 2022 | 0.32% | 0.34% |
| ETH | 2023 | 0.29% | 0.10% |
| ETH | 2024 | 0.24% | 0.14% |
| ETH | 2025 | 0.39% | 0.23% |
| ETH | 2026 | 0.45% | 0.14% |

- IV = 999 appears on 516 BTC rows and 647 ETH rows (the maximum). It looks like a cap or sentinel; it is 12% (BTC) and 10% (ETH) of the above-300 rows. Treat it as missing.
- Every zero-IV row has trades (buy + sell > 0), so zero is a missing code, not a volatility.

## Caveats

- 2026 is partial in every table that uses the full year (the flow grid stops at 2026-10-31; the Binance klines at 2026-09-30).
- Section 2 is a crude signed notional with no delta, as asked. It is not a position measure.
- ETH 2022 and 2025 have many high-IV rows (above 300); not checked further.
- Section 4 uses first trades, not listing dates.
