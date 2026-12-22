# Track B forced flows: data sources fetched and forward routes probed (2026-12-21, 0 trials)

Data for the Track B campaign (task edge-flows-1: R650 b_liqflow_v1, R651 b_etffix_v1, R652 b_liqlag_v1). This page
counts rows, files and bytes only. No price change or return of any kind was computed on these data.

## Fetched

| Folder | Script | Content | Files | Size |
|---|---|---|---|---|
| data/tardis_free/liquidations | scripts/fetch_tardis_free.py | Tardis free first-of-month grouped `PERPETUALS` liquidation CSVs, raw, binance-futures, bybit, okex-swap, 2021-01-01..2026-12-01 | 216 of 216 | 73 MB |
| data/tardis_free/bars100ms | scripts/fetch_tardis_free.py | 100 ms trade bars (first, last, low, high, buy/sell qty and notional, n) derived while streaming each Tardis trade file; raw trade files not kept | 1062 of 1080 | 3.9 GB |
| data/tardis_free/okx_instruments.json | scripts/fetch_tardis_free.py | OKX ctVal, ctMult, ctValCcy, tickSz of the five swaps (current values) | 1 | 4 KB |
| data/binance_1m | scripts/fetch_binance_klines_1m.py | Binance 1m klines BTCUSDT, ETHUSDT, USD-M and spot, monthly zips 2023-01..2026-11 and daily zips 2026-12-01..2026-12-20, each checked against its `.CHECKSUM` | 268 of 268 | 359 MB |

Provenance: [docs/provenance/tardis_free.json](../provenance/tardis_free.json) and
[docs/provenance/binance_1m.json](../provenance/binance_1m.json). Manifests: data/tardis_free/manifest.json and
data/binance_1m/manifest.json. No 2020 day or month was requested (reserved sample, docs/GATES.md).

Missing Tardis trade files (HTTP 400, the instrument was not yet listed): bybit SOLUSDT and DOGEUSDT 2021-01..2021-06,
bybit XRPUSDT 2021-01..2021-05, okex-swap SOL-USDT-SWAP 2021-01 (listed 2021-01-22). Every liquidation day is present.
Binance spot 2023-03 has 44,560 of 44,640 minutes for both symbols (the 2023-03-24 spot halt).

Conventions (from the [Tardis data-types page](https://docs.tardis.dev/downloadable-csv-files/data-types)):
liquidation `side` buy means a short position was liquidated and sell means a long position was liquidated; trade
`side` is the taker side; `amount` is base coin on Binance and Bybit linear, contracts on OKX (multiply by ctVal: BTC
0.01, ETH 0.1, SOL 1, XRP 100, DOGE 1000). Binance's forceOrder stream after 2021-04-27 shows at most one liquidation
per symbol per second, so Binance rows undercount true liquidations. Bybit's PERPETUALS file also holds inverse
contracts.

## Forward-data routes probed

1. **OKX liquidation orders REST** works, no key:
   `https://www.okx.com/api/v5/public/liquidation-orders?instType=SWAP&uly=BTC-USDT&state=filled&limit=100`.
   One object per underlying with `details` rows `{bkLoss, bkPx, ccy, posSide, side, sz, time, ts}` (sz in contracts,
   posSide long/side sell for a liquidated long). Cursor pagination with `after=<oldest ts of the previous page>`
   works: three pages walked back from 17:55 to 15:13 UTC on 2026-12-21 (100 rows each). An arbitrary `after` 1, 3, 8
   or 30 days back returned an empty list, so the reachable depth is short (hours, at most about a day) and the
   route only serves a live collector polling every few minutes, not a backfill.
2. **OKX daily trade zips** work, no key, every calendar day (not only the first of the month). Index:
   `https://www.okx.com/api/v5/public/market-data-history?module=1&instType=SWAP&instFamilyList=BTC-USDT&dateAggrType=daily&begin=<ms>&end=<ms>`
   returns file names, sizes and URLs. File pattern:
   `https://static.okx.com/cdn/okex/traderecords/trades/daily/<YYYYMMDD>/BTC-USDT-SWAP-trades-<YYYY-MM-DD>.zip`.
   2026-12-20 is 21.9 MB zipped, 226 MB CSV, 3,798,718 trades, columns
   `instrument_name,trade_id,side,price,size,created_time,source` (ms clock). 2022-06-15 exists (14.1 MB);
   2021-03-15 returns 404, so the archive starts between those dates. This is the forward and dense-history trade
   source for OKX; it has no liquidation flag.
3. **Coinbase 1m candles** work, no key: `https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60`
   (latest 300) and with `start`/`end` ISO times for history (2024-01-10 14:00..19:00 returned 301 rows). Rows are
   `[time s, low, high, open, close, volume]`, newest first, at most 300 per request. Served through Cloudflare; no
   rate-limit headers were returned; Coinbase documents about 10 public requests per second per IP.
4. **US spot-ETF daily flows or shares outstanding, no key:**
   - [bitbo.io ETF flows](https://bitbo.io/treasuries/etf-flows) works: an HTML table of daily net flows in USD
     millions per fund (IBIT, FBTC, GBTC, BTC, BITB, ARKB, HODL, MSBT, BRRR, EZBC, BTCO, BTCW, BITA) for about the
     last 10 trading days (newest 2026-12-18). No history in the page, so it is a forward route only (scrape daily
     and append).
   - SEC EDGAR XBRL
     [IBIT shares outstanding](https://data.sec.gov/api/xbrl/companyconcept/CIK0001980994/dei/EntityCommonStockSharesOutstanding.json)
     works with a User-Agent: 12 quarterly points (latest 2026-10-31, 1,434,080,000 shares). Quarterly only.
   - iShares IBIT fund and holdings downloads (`.../1521942788811.ajax?fileType=xls...`,
     `.../1467271812596.ajax?fileType=csv...`) return the HTML site page, not the file, even with a Referer.
   - [coinglass ETF page](https://www.coinglass.com/etf/bitcoin) is a JavaScript app with no flow data in the
     server HTML; `capi.coinglass.com/api/etf/flow` returns an empty success object; the open API needs a key.
   - farside.co.uk returns 403 (Cloudflare), as noted at planning.
   - No no-key source of daily flow history was found. R651 must stand on the 1m klines alone, with flow
     conditioning left to a forward collector of the bitbo table.

## Not fetched, for later lanes

- Tardis free `quotes` (top of book) and `book_snapshot_25` files exist on the same first-of-month days (BTCUSDT
  quotes about 20 MB a day). A passive-fill model for R650 would be tighter with them; the full universe would exceed
  this track's 18 GB budget, BTC and ETH only on three venues would be roughly 9 GB raw (6 symbol-venues x 72 days x about 20 MB),
  less if reduced to 100 ms bars while streaming.
- OKX daily trade zips 2022-onward for every day (about 15-25 MB a day per symbol for BTC) would turn the OKX sample
  from 72 days into about 1,600 days of trades, without liquidation flags.
