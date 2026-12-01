# Spec: does the xyz equity perp price the dividend before the ex-date? (D1, 2026-12-01)

No P&L or return is computed here. Scratch: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room2/`.

## API (tested 2026-12-01, one request each, 20 s timeout)

- **fundingHistory has `premium`.** Verbatim, `xyz:AAPL` 2026-08-07 00:00 and 01:00 UTC:
  `{"coin":"xyz:AAPL","fundingRate":"0.0000048055","premium":"-0.0002231121","time":1786060800071}`
  `{"coin":"xyz:AAPL","fundingRate":"0.00000625","premium":"-0.0001516469","time":1786064400023}`
  Hourly. The 2026-08-07..11 window returned 96 rows. **A call returns at most 500 rows** (test: 2026-05-01 onward gave
  500, last 2026-05-21), so a 5-month pull needs paging.
- **candleSnapshot works, hourly.** Verbatim, `xyz:AAPL` 1h:
  `{"t":1786060800000,"T":1786064399999,"s":"xyz:AAPL","i":"1h","o":"312.49","c":"312.46","h":"312.8","l":"312.03","v":"998.915","n":457}`
  `{"t":1786064400000,"T":1786067999999,"s":"xyz:AAPL","i":"1h","o":"312.45","c":"312.45","h":"312.5","l":"311.44","v":"1507.85","n":716}`
  97 rows for the 96 h window (both ends included). Assumed: these are traded candles, not oracle or mark.
- **Historical oracle: none found.** `metaAndAssetCtxs` with `dex:"xyz"` returns only the current `oraclePx`, `markPx`,
  `premium`. I tested no other endpoint.

## HELD DATA

- `scripts/fetch_hip3stock.py` `funding()` requests `["time","fundingRate","premium"]`, and `scripts/fetch_hip3list.py`
  writes only `t` and `rate` (`fetch` function). **The premium was fetched and dropped at save.**
- Prices parquet: `t`, `close`, `volume` (4 h bars). Not the oracle.
- `data/hip3list/funding/xyz_AAPL.parquet`: 8,721 rows, first 2025-11-21 15:00 UTC, last 2026-11-19 23:00 UTC.
- Binance: `data/markPriceKlines_1h/AAPLUSDT.parquet` (4,318 rows) and `data/klines_1h/AAPLUSDT.parquet` (4,259 rows)
  both end 2026-09-30 23:00 UTC. MSFT and NVDA files exist for both. The mark file's early bars are flat with zero
  volume, so check them before use.

## EVENTS

Binance atom (`binance_atoms.csv`, rate in bp; D/P taken as the negated atom, an assumption not checked against
Binance's dividend amounts). Listed on the HIP-3 universe:

| # | Name | Ex-date (00:00 UTC) | Atom bp | xyz usable |
|---|---|---|---|---|
| 1 | AAPL | 2026-05-11 | 9.22 | yes |
| 2 | MSFT | 2026-05-21 | 21.79 | yes |
| 3 | NVDA | 2026-06-04 | 11.68 | yes |
| 4 | GOOGL | 2026-06-08 | 6.01 | yes |
| 5 | BABA | 2026-06-11 | 92.29 | yes |
| 6 | META | 2026-06-15 | 9.12 | yes |
| 7 | AVGO | 2026-06-22 | 16.18 | yes (listed 06-03, baseline 19 days) |
| 8 | MU | 2026-07-06 | 1.46 | below the 5 bp floor |
| 9 | AAPL | 2026-08-10 | 8.64 | yes |
| 10 | MSFT | 2026-08-20 | 18.74 | yes |
| 11 | GLW | 2026-08-31 | 19.00 | **no**: xyz has no funding rows 08-24..10-01, first 10-06 |
| 12 | GOOGL | 2026-09-04 | 6.41 | yes |
| 13 | NVDA | 2026-09-10 | 11.17 | yes |
| 14 | AVGO | 2026-09-21 | 18.12 | yes |
| 15 | META | 2026-09-21 | 7.80 | yes |
| 16 | LRCX | 2026-09-23 | 10.57 | **no**: same gap, first 10-06 |

Median atom of all 16: 10.87 bp. **Usable: 13** (MU, GLW, LRCX excluded). The 16 atoms are on 10 names.

## MEASUREMENT SPEC (freeze before any premium is pulled)

1. Event window W: the four hourly premium rows at 20, 21, 22, 23 UTC on ex−1 (16:00-20:00 ET under EDT). Mean premium
   in bp.
2. Baseline B: the same four hours on each of the 30 days ex−31..ex−2. Skip any day that falls in another event's
   window on the same name. Require at least 10 days.
3. shift = mean(W) − mean(B). Expected sign if priced: negative (a discount).
4. r = −shift / (D/P), D/P = −atom, both in bp. Priced means r near +1.
5. Decision on the median of r over usable events:
   - **priced** if median r ≥ 0.5;
   - **not priced** if median r ≤ 0.25;
   - **inconclusive** otherwise.
6. Report the bootstrap 80% interval of the median, and each event's r.

## POWER (simulation, 13 events, noise sd 3.8 bp)

The noise is taken from `xyz:AAPL` premium over two baseline weeks, 2026-07-20..08-02 (336 hourly rows, not a return):
- hourly premium sd 4.45 bp; mean −2.16 bp, so baseline subtraction is required;
- day-level mean over hours 20-23 UTC: sd 3.75 bp over 14 days (13 df, so uncertain).

| true share priced β | P(priced) | P(not) | P(inconclusive) |
|---|---|---|---|
| 0 | 0.00 | 0.99 | 0.01 |
| 0.25 | 0.01 | 0.50 | 0.49 |
| 0.5 | 0.50 | 0.01 | 0.50 |
| 0.75 | 0.99 | 0.00 | 0.01 |
| 1.0 | 1.00 | 0.00 | 0.00 |

At sd 10 bp (a stress case for event-day noise): β 0 gives not-priced 0.87; β 1 gives priced 0.98. Thirteen events
separate "priced" from "not priced" only at the extremes. β 0.25 to 0.5 stays inconclusive.

## FETCH SIZE

- Rows: 10 names × 3,672 hours (2026-05-01..09-30) = **36,720 rows**.
- Calls: 8 per name (500 rows each), **80 calls**, at 1 s pacing, about 2 min.
- Raw JSON: about 3.5 MB (assumed 94.6 bytes per row, measured on the 500-row sample). Parquet with t, premium, rate
  is well under 1 MB.
- The held file already has `rate`, so refetch only for `premium`. Keep the raw JSON in the scratchpad and hash it.

## RISKS

1. **The oracle rule may make the window blind.** A reader said the oracle follows the external price while US
   sessions are open and uses an internal 30-minute EMA when they are closed. The window 16:00-20:00 ET is closed. If
   the EMA is of the perp itself, the premium is near zero by construction and a null means nothing. I could not check
   this. The trade.xyz `markets/stocks/us.md` page was not reached (my guessed host returned 404). **Check it before
   the freeze;** if the EMA holds, move W to the 15:00-16:00 ET session.
2. D/P = −atom is assumed. Binance's clamp and the funding formula may not make the atom equal the dividend.
3. 13 events, one name for the noise (13 df). Use sd 6 to 10 as stress.
4. The premium is a funding-premium field. Its definition (mid or impact, relative to oracle) is not checked on a docs
   page.
5. AVGO's baseline is 19 days, not 30.
6. A "not priced" call says the premium does not show the gap. It does not show that the short earns D net of fees
   (~19 bp at taker, per the audit).
