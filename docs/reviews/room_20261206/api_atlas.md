# Axis E: public API atlas, funding-gap screen and new-test proposals (2026-12-06)

**Status: evidence and exploration, not a result.** No registry, PREREG, data or existing file was touched. Nothing here
is pre-registered, so every number below is EXPLORATORY and "seen". Probes ran from this sandbox on 2026-12-06
(16:40-17:20 UTC), keyless, no credentials, no orders, no cookies. A 403 or 451 was recorded and the host left alone.

**Read first:** `docs/DATA_SOURCES.md`, `registry/data_manifest.csv`, `docs/reviews/venue_access_fr_20261110.md`,
`scripts/run_bitstamp_gap.py` (the engine), `registry/rounds.csv` (R275 R277 R288 R391 R509 R519 R524 R525 R535, plus
R507 R508 R511 R512 R515 R533 R549 R550 R551 for the exclusion list) and `registry/methods.csv`.

## 0. Answers first

| Question | Answer |
|---|---|
| Sources probed | 46 (the 29 named in the brief, counting OKX / OKX EEA and Coinbase Intl / Advanced separately, plus 17 extras) |
| Reachable with keyless data | **39 of 46** |
| Partly reachable | 1: Bybit (API walled 403, only its `public.bybit.com` trade archive answers) |
| Not usable | 6: SEC EDGAR (403), Coinbase International (its API host now redirects to `www.deribit.com`), and four key-gated aggregators (CoinGlass, Coinalyze, Laevitas, CryptoCompare) |
| Walls seen | Binance REST 451 (3 of 3), Bybit API 403 (CloudFront country block), SEC 403 (5 of 5), dYdX `fills` 403 GEOBLOCKED, Hyperliquid S3 archive 403 (requester pays). No 429 at 1 request per second. |
| Probe requests | **320** (budget 400), all at most 1 per second |
| Screen requests | 882 (8 listing calls, 3 format checks, 871 funding pages), about 57 MB transferred (budget 200 MB), each host at about 1 request per second |
| Trial ledger | **220**: 20 venue pairs, each tried on 10 coins = 200 pair x coin cells, plus the 20 pair portfolios |
| Best 3 pairs (all pairs) | Bitstamp + Aster, Bitstamp + Kraken, Bitstamp + Extended (details below) |
| Best 3 pairs without a Bitstamp leg | Hyperliquid + dYdX, Deribit + Aster, Aster + dYdX |
| Proposals | 5 new tests in section 4 (none duplicates an existing round; one unblocks queued M304/M514) |

Best three, funding-only, R549's engine at 2x cost (6.5 bp x 2 per unit of position change), 365 days
2025-12-06 .. 2026-12-05, 10 coins, net per year on one-leg notional:

| Pair | Net 2x | NW t (lag 10) | Holm p, m = 20 | Holm p, m = 220 | Robust check: 30-day-block t (df 11), Holm m = 20 |
|---|---:|---:|---:|---:|---:|
| Bitstamp + Aster | +8.14% | 7.24 | 4.7e-12 | 5.1e-11 | 4.47, 0.009 |
| Bitstamp + Kraken | +6.15% | 6.29 | 3.1e-09 | 3.5e-08 | 4.19, 0.014 |
| Bitstamp + Extended | +7.25% | 6.20 | 5.1e-09 | 6.1e-08 | 3.90, 0.022 |

Read these with three cautions (section 3.6): the six Bitstamp pairs share one leg and are one bet, not six; Bitstamp's
funding unit and formula are unverified (R549, `room_20261204/bitstamp_verify.md`); and this is funding only, with no
price leg, margin or capacity.

## 1. How the probes were run

- One Python client, one request per second across all hosts, honest user agent
  (`axisE-atlas-probe/1 (public keyless research; no credentials)`), no retries, no redirect games, no header spoofing.
  A host answering 403 or 451 twice in a row was skipped for the rest of the run (Bybit only; Binance REST and SEC were
  already uniform walls).
- Where a venue offers a documented `Range` header (Hyperliquid leaderboard, Tardis sample file) one ranged GET was used
  instead of the full file.
- "Depth" below is what a request returned, not what the docs promise. A depth probe asks for a window far back
  (for example 400 days) and records whether rows come back. Depth shown as ">= X" means X returned rows and the
  deeper probe was not made.
- "Rate limit" is only what response headers showed. Where no header came back the cell says "none returned".
- Held: **H** = a `data/` folder exists (`docs/DATA_SOURCES.md`, `registry/data_manifest.csv`), **R** = a live recorder,
  **-** = nothing found by grep in `scripts/`, `lab/`, `docs/`, `registry/`.

## 2. The atlas

### 2.1 Perpetual-futures venues (funding, candles, trades, books, open interest, liquidations)

| Venue | Probe result | Funding history | Candles | Trades / book | OI | Liquidations | Rate limit seen | France (from `venue_access_fr_20261110.md` unless stated) | Lab holds |
|---|---|---|---|---|---|---|---|---|---|
| **Bitstamp (Robinhood) perps** `www.bitstamp.net/api/v2` | 11 of 12 ok | 8-hourly, first print 2024-09-27 (100 per page, `until_timestamp`; an `until` in 2024-01 answers 400) | `ohlc` step 3600 and 86400, rows at -700 d | `transactions` (last day), book snapshot only | in `ticker` (current) | none public | none returned | Not in the file. `room_20261204/web_carry_new.md` C1: Robinhood publishes a French-language specific-information document, so France looks served; not verified. MiFID MTF, appropriateness test | H `bitstamp_perps` (24 perps, funding from 2024-09-27), `bitstamp_gap`, `bitstamp_px`; books forward only |
| **Hyperliquid** `api.hyperliquid.xyz/info` (+ `stats-data`, explorer RPC) | 30 of 31 ok; S3 archive 403 (requester pays) | hourly, **BTC from 2023-05-11**, 500 rows per request (`startTime:0`); HYPE from 2024-12-05 | 1d from >= 2023-05-01; **1h only the last 5,000 bars** (a window 400 d back is empty); 1m recent | `recentTrades` (10 latest) carries **buyer and seller addresses** (`users`); `l2Book` snapshot; HIP-4 outcome markets (below); explorer RPC `blockDetails` answers for block 1,000,000 (2023-03-02) | `metaAndAssetCtxs` (current only) | per address through `userFills` (the `liquidation` object is in the docs scout, `room_20261203/scout_hl_liquidations.md`); `userFillsByTime` 119 d back returned [] for the one address tried | none returned (lab paces 0.5-1 s) | "Not excluded, as reported"; primary terms unread. Wallet-only, no authorisation anywhere | H `hyperliquid` (234 coins, funding 2023-05..), vaults (HLP), `bitstamp_gap/hl_funding`, `oracle_echo`, `rth_night`; R `commodity_perps`, `hft`. **Not held:** outcome markets, `predictedFundings`, leaderboard snapshots (M065 says the scraper is not scheduled), `userFills`, `clearinghouseState` |
| **Lighter** `mainnet.zklighter.elliot.ai/api/v1` | 13 of 15 ok; `export` and `positionFunding` need auth (400) | hourly, **from mid-January 2025** (2025-01-01 window empty; the lab says 2025-01-17) | 1h `candles` | `recentTrades` and `trades?cursor=` give **ask and bid account ids** (100 trades = 102 KB); a cursor far back returned nothing, so no deep trade history seen; `orderBookOrders` | `exchangeStats`, `orderBookDetails` | none | none returned (lab uses 1 worker, 2 s pause) | Terms (29 Dec 2025) do not name France or the EU | H `lighter_hist`; R `lighter_book`, `lighter_trades` (WTI, NATGAS, BRENT), `lighter_index`. `funding-rates` (below) not held |
| **dYdX v4 indexer** `indexer.dydx.trade/v4` | 9 of 11 ok; **`fills` 403 GEOBLOCKED** (message cites the user's jurisdiction); one endpoint timed out | hourly, >= 2024-01 (row at 2024-01-01 returned) | hourly and daily with `startingOpenInterest` | `trades` has no addresses; `orderbooks`; fills with addresses are the geoblocked part | in candles | no public stream | `ratelimit-limit` 100 (1000 for candles) | Terms not checked | H `dydx_hist` (2023-10..) |
| **Paradex** `api.prod.paradex.trade/v1` | 8 of 9 ok; liquidations need a JWT (401) | **5-second ticks** (`funding_rate_8h` per tick), >= 2024-06 (900 d probe returned rows); 100 rows per page, so one coin-year is about 6.3M rows | `markets/klines` (60 min) | `trades`, `orderbook`, `markets/summary` | in summary | needs JWT | `X-Ratelimit-Limit` 50 per 1 s window | Not in the file | **-** |
| **Extended** (Starknet) `api.starknet.extended.exchange/api/v1` | 8 of 9 ok | hourly, 1,000 rows per page, >= 400 d (800 d back is empty) | `info/candles/{m}/trades` | `orderbook`, `trades` | `info/{m}/open-interests` (daily) | none seen | none returned | Not in the file | **-** |
| **Kraken Futures** `futures.kraken.com` | 21 of 21 ok | hourly, **one year only** (BTC first row 2025-12-03); `relativeFundingRate` per hour | `api/charts/v1/trade` 1h and 1d, 1d from >= 2022-10 | `api/history/v3/.../executions` with a `before` cursor (>= 2025-01); full `orderbook` | `instruments`/`tickers` (current); **`analytics/.../open-interest` from >= 2023-07** | `analytics/.../liquidation-volume` (one series per product) from >= 2024-03 | none returned | Not tested in the file; Kraken EEA derivatives are in the lab's queue (R418/R487/R509); owner brief lists Kraken EU as reachable | H `kraken_hist` (candles 2022-03.., funding 2025-10-15..), `rawtape` kbook/ktrade, `commodity_perps`. **Not held:** `analytics` (OI, liquidation-volume, long-short-info, top-traders, cvd) |
| **Deribit** `www.deribit.com/api/v2/public` | 22 of 24 ok; `get_last_settlements_by_currency` answers "method switched off by admin" | hourly (`interest_1h`), BTC-PERPETUAL **from 2019-07**; USDC perps from creation (BTC_USDC >= 2025-01) | `get_tradingview_chart_data` | `history.deribit.com` trades: rows for 2025-01-01 and later, **empty for 2024-10-01 and every older day tried** (see 5.2); `get_order_book`, `ticker` | `get_book_summary_by_currency` (options, current chain: OI, mark IV, bid/ask) | `liquidation` field on trades per the docs; not checked | none returned | In the brief's list; not covered in the file | H `deribit_trades` (2016-11..2026-09), `deribit_perps` (R519), `deribit` (index, DVOL); R `deribit_chain`, `option_expiry` |
| **Bitfinex** `api-pub.bitfinex.com/v2` | 15 of 16 ok (my book `len` was invalid) | `status/deriv/{key}/hist`, >= 2022-01; about one row per minute (60 s spacing checked), 5,000 per page, so a coin-year is about 105 pages and about 100 MB | `candles/trade:1h:tBTCF0:USTF0` | `trades/.../hist` | `status/deriv` (current); **`stats1/pos.size:1h:tBTCUSD:long\|short/hist`: margin long and short sizes, hourly, >= 2022-01** (2019 empty) | **`liquidations/hist`: public, >= 2022-01** (2019 empty) | none returned | In the brief's list; not covered in the file | `lab/bitfinex.py` and R507/R524/R533 funding. **Not held:** `pos.size`, `liquidations/hist` |
| **OKX** `www.okx.com/api/v5` | 13 of 15 ok; `insurance-fund` needs `instFamily` (400); the static-download listing 404s | `funding-rate-history`: 100 prints (33 days); **`after` = 100 d back is empty**, so about 3 months | `history-candles` back to 2025-04 at -600 d | `history-trades` (recent) | `public/open-interest` (current); Rubik `open-interest-volume` and `long-short-account-ratio` (1D; a 400-day window answers 50030 "illegal time range") | `public/liquidation-orders` (recent, with bankruptcy price) | none returned | OKX Europe X-Perps open to the 30 EEA countries per OKX's own guide (file, "OKX Europe X-Perps"); account and appropriateness test decide | H `okx_xperp` (3 months), R `funding_board`; `oracle_echo` |
| **OKX EEA** `eea.okx.com/api/v5` | 3 of 3 ok | my id `BTC-USDC-SWAP` does not exist (51001); `instruments` lists `BTC-USD-SWAP` style ids | not probed | not probed | `open-interest?instType=SWAP` ok (77 KB) | not probed | none returned | as above | H `okx_xperp` |
| **Bybit** `api.bybit.com/v5` | **403** (CloudFront "block access from your country") twice, then skipped. `public.bybit.com/trading/` listing 200 and a daily file HEAD 200; `premium_index` path 404 | blocked here. Live Bybit funding is visible through Hyperliquid `predictedFundings` and Lighter `funding-rates` (below) | blocked | `public.bybit.com/trading/BTCUSDT/` daily trade files | blocked | blocked | n/a | Not in the file | R `rawtape`, `hft` (websocket) |
| **Bitget** `api.bitget.com/api/v2/mix/market` | 12 of 13 ok | `history-fund-rate`: pages 1-3 have rows, **page 4 is empty**, so about 300 prints (about 100 days) | `history-candles`, a 400-day-old hour returned | `fills-history` | `open-interest` (current) | none | `x-mbx-used-remain-limit` counted down from 19-20 on most endpoints and showed 4 on history-candles | Not in the file | R `funding_board` (live only) |
| **Gate** `api.gateio.ws/api/v4/futures/usdt` | 7 of 9 ok | API: **180 days** (`from` older answers 400); bulk S3 archive holds all | `contract_stats` and `premium_index` | `trades`; `liq_orders` | `contract_stats`: `open_interest`, `lsr_taker`, `lsr_account`, 180 days at 1h | `liq_orders` (public) and `long_liq_size`/`short_liq_size` in `contract_stats`, 180 days | `X-Gate-RateLimit-Limit` 200 per window (reset timestamp returned) | **Excluded** (global agreement clause 2.5) | H `gate_hist` (2020-01.., everything) |
| **KuCoin Futures** `api-futures.kucoin.com/api/v1` | 7 of 7 ok | back >= 700 d (rows returned at -700 d) | `kline/query` | `trade/history`, `ticker` | in `ticker`/`contracts` | none | `gw-ratelimit-limit` 2000 per about 30 s | **Excluded** (Art. 17(5)) | H `kucoin_hist` |
| **MEXC** `contract.mexc.com/api/v1/contract` | 8 of 8 ok | BTC: 1,618 prints (17 pages of 100, about 540 days; page 50 empty) | `kline` | `deals`, `depth` | `ticker` (`holdVol`) | none | none returned | **Excluded** (terms of 13 Oct 2026) | H `mexc_hist`, `mexc_tradfi`; R tape |
| **Aster** `fapi.asterdex.com/fapi/v1` | 5 of 7 ok; `allForceOrders` "out of maintenance" (400); `futures/data/openInterestHist` 404 | 1,000 rows per page, >= 400 d (first row 2025-11-02 in the old window); most coins settle every 8 h, HYPE every 4 h | `klines` | `premiumIndex` | `openInterest` (current) | endpoint down | `X-MBX-USED-WEIGHT-1M` counted | Terms "do not name France" (R511) | `lab/aster.py` forward lanes R511/R512; no history folder |
| **Backpack** `api.backpack.exchange/api/v1` | 3 of 3 ok | `fundingRates`, hourly rows, paging by `offset` (offset 2000 returned rows from 2026-09) | not probed | not probed | `openInterest` | not probed | none returned | Not in the file | **-** |
| **Aevo** `api.aevo.xyz` | 3 of 3 ok | `funding-history` hourly, nanosecond timestamps, >= 2024-01 | not probed | not probed | not probed | not probed | none returned | Not in the file | **-** |
| **Orderly** `api.orderly.org` | 2 of 2 ok (millisecond timestamps; seconds returned an empty page) | `funding_rate_history`, 60 rows per page | not probed | not probed | not probed | not probed | none returned | Not in the file | **-** |
| **GRVT** `market-data.grvt.io/full/v1` | 2 of 2 ok | `funding` POST, 8 h interval, >= 400 d; the rate field reads 0.01 (percent units, unverified) | not probed | not probed | not probed | not probed | `x-ratelimit-limit` 1500 | Not in the file | **-** |
| **Variational** `omni-client-api.prod.ap-northeast-1.variational.io` | 1 of 1 ok (300 KB `metadata/stats`) | not probed | not probed | not probed | in stats | not probed | none returned | Not in the file | referenced by scripts |

### 2.2 Binance, Coinbase and spot venues

| Source | Probe result | What it serves | Lab holds |
|---|---|---|---|
| **Binance REST** (`fapi`, `api`) | **451** on 3 of 3 ("restricted location") | nothing | all of it comes from the archive (below) |
| **Binance archive** `data.binance.vision`, `data-api.binance.vision` | 9 of 14 ok. HEAD 200: monthly `fundingRate` (2026-10), daily `metrics` (2021-12-01 and 2026-12-01: OI and long-short ratios), `bookTicker` (2024-01-01), `aggTrades`, `bookDepth`, options `EOHSummary` (2023-06-01). **`liquidationSnapshot` 404** (2021-06-01 and 2023-06-01). S3 listing 200. `data-api` spot klines 200 | funding, OI, books, trades, options | H most folders in `docs/DATA_SOURCES.md` |
| **Coinbase International** `api.international.coinbase.com` | 6 of 6 returned **HTML after a redirect to `www.deribit.com`**. Not an API any more | nothing | - |
| **Coinbase Advanced** `api.coinbase.com/api/v3/brokerage/market` | 4 of 4 ok, no key: `products?product_type=FUTURE` (for example `BIP-20DEC30-CDE`), 1h candles, `product_book`, `ticker` | spot and CDE futures quotes | H `coinbase` (BTC-USD, ETH-USD, USDT-USD candles) |
| **Coinbase Exchange** `api.exchange.coinbase.com` | 3 of 3 ok: daily candles from 2016-01, `trades`, L2 `book` | spot premium inputs | same |
| **Kraken spot** `api.kraken.com/0/public` | 2 of 2 ok (`Ticker`, `OHLC` XBTEUR) | EUR spot | - |
| **Tardis** | `api.tardis.dev/v1/exchanges/deribit` 200 (availability metadata). The free first-day-of-month sample answers **GET 206, HEAD 404** (Deribit trades 2024-06-01) | one free day per month, per exchange | - |

### 2.3 DeFi, macro, ETF, filings

| Source | Probe result | Depth and content | Rate limit seen | Lab holds |
|---|---|---|---|---|
| **Pendle / Boros** | `api-boros.pendle.finance/apis/v1/markets` 200 (92 KB); `historical-data.boros.finance` 200; `api-v2.pendle.finance` markets 200 | markets and monthly files | `x-ratelimit-limit` 200, weekly 100,000,000 (Boros) and 200,000 (Pendle v2) | H `boros` (R412) |
| **DefiLlama** | 7 of 8 ok (`protocols`, `overview/dexs`, `coins.llama.fi`, `yields`, `stablecoins`); **`overview/derivatives` 402** (paid); `coins/chart` for 2017 returned `{}` | TVL, fees, dex volume, yields, stablecoins | none returned | H `defillama`, `unlocks`, `macro` |
| **CoinGecko** | 5 of 6 ok: `derivatives` (per contract and exchange `funding_rate`, `open_interest`, 42 KB), `derivatives/exchanges`, `market_chart` (365 d). `market_chart/range` older than 365 d: **401** | current cross-venue funding and OI board | none returned | **-** (DATA_SOURCES: "not downloaded yet") |
| **Farside** `farside.co.uk/bitcoin-etf-flow-all-data/` | **200, 876 KB**, a table of daily US$ million net flow for IBIT FBTC BITB ARKB BTCO EZBC BRRR HODL BTCW MSBT GBTC BTC and Total, **2024-01-11 .. 2026-12-04** (parentheses = outflow). The site menu also lists Ethereum, Solana, Hyperliquid and Zcash ETF flow pages (not fetched) | spot-ETF net flows | none | **-** (M514 and `LESSONS.md:261` say Farside returned 403; see 5.1) |
| **Yahoo** `query1.finance.yahoo.com/v8/finance/chart` | 3 of 4 ok (IBIT 1h 5 d; `^GSPC` monthly max; BTC-USD 5m 1 d); `v7/finance/options` 401 | ranges returned: 1h for 5 d, 5m for 1 d, monthly bars for max | none returned | H `markets` |
| **StockAnalysis** | 2 of 2 ok (HTML: IBIT page and history) | ETF tables, scrape only; terms unread | none | **-** |
| **FRED** | 3 of 4 ok: `fredgraph.csv` (DGS10 from 1962-01-02); **`alfred.stlouisfed.org/graph/alfredgraph.csv?vintage_date=` returns a vintage** (GDPC1 as of 2020-01-01); `api.stlouisfed.org` without a key 400 | macro, and point-in-time vintages | none | H `macro` (latest vintage only) |
| **SEC EDGAR** | **403 on 5 of 5**: `data.sec.gov` submissions and companyfacts, `www.sec.gov` tickers and `getcurrent` atom, `efts` full text. My client string carried no contact, which SEC's policy asks for; I did not retry with another string | filings | - | `scripts/fetch_edgar_earnings.py` exists; the manifest says EDGAR "needs an owner decision on the contact" |
| **CFTC COT** `publicreporting.cftc.gov` | 4 of 4 ok: Socrata TFF (`gpe5-46if`) and disaggregated (`72hh-3qpy`); `FinFutWk.txt` HEAD 200; `fut_fin_xls_2025.zip` HEAD 200. TFF rows include Coinbase Derivatives "perp style" contracts | weekly positioning | none | H `scripts/fetch_macro.py` `cot_crypto` |
| **Deribit options** | see 2.1: `get_book_summary_by_currency` (current chain), `get_volatility_index_data` (DVOL), `history.deribit.com` trades | OI, IV, trades | none | H R (see 2.1) |

### 2.4 Aggregators with a free tier, prediction markets, chain data

| Source | Probe result | Note |
|---|---|---|
| **CoinGlass** `open-api-v4.coinglass.com` | 200 with body `{"code":"401","msg":"API key missing."}` | key needed |
| **Coinalyze** `api.coinalyze.net` | 401 "Invalid/Missing API key" | key needed |
| **Laevitas** `api.laevitas.ch` | 400 "Api Key is Required" | key needed |
| **CryptoCompare** `min-api.cryptocompare.com` | 401 (2 of 2) | key needed |
| **Santiment** GraphQL | 200 with data (price_usd daily, one day) | `x-ratelimit` 100 per minute, 500 per hour, **1,000 per month** |
| **Blockchain.com charts**, **mempool.space**, **Blockchair** | 200, 200, 200 | chain stats and fees, keyless |
| **Polymarket** (`gamma-api`, `clob`) | 200, 200 (`prices-history` returned an empty history for the one market id tried) | France is close-only per `room_20261204/web_outcome_rwa.md` |
| **Kalshi** `api.elections.kalshi.com/trade-api/v2` | 200 | France restricted per the same file |

### 2.5 Live cross-venue snapshots that replace walled hosts (two requests, new to the lab)

| Endpoint | What one call returns | Why it matters |
|---|---|---|
| `GET mainnet.zklighter.elliot.ai/api/v1/funding-rates` | 739 rows: `exchange` in {lighter 216, bybit 196, binance 194, hyperliquid 133}, `symbol`, `rate` | Live **Binance and Bybit** funding from a host that is not walled. The lab's `funding_board` records Gate, Hyperliquid, OKX, Bitget, KuCoin, dYdX only |
| `POST api.hyperliquid.xyz/info {"type":"predictedFundings"}` | 235 coins x {BinPerp, BybitPerp, HlPerp}: `fundingRate`, `nextFundingTime`, `fundingIntervalHours` | Same, with each venue's interval (Binance 4 h on the first row) |

Both are current-only. A recorder makes them a point-in-time history. Neither gives history on request.

## 3. Funding-gap screen (EXPLORATORY)

### 3.1 Question and rules (copied from the engine, not re-derived)

Does a trailing-sign funding-gap rule earn after 2x cost on venue pairs beyond Bitstamp-Hyperliquid, on funding only?
The runs import `scripts/run_bitstamp_gap.py` read-only (`aggregate`, `evaluate`, `decide`, `stats_block`), so these
definitions are the engine's own:

- Day axis 00:00 UTC. Gap `G_d` = (venue 2 funding summed over (d-1, d]) minus (venue 1 funding summed over (d-1, d]),
  prints rounded to the nearest hour. A day is observed only with exactly the expected number of prints on distinct
  hours. The expected number is each venue-coin's modal prints per day (24 hourly, 3 eight-hourly, Aster HYPE 6).
- `S_d` = sign of the mean of `G` over days d-14..d-1 when at least 10 are observed and |mean| x 365 >= 5%, else 0. The
  position earns `S_d x G_d`.
- Cost 6.5 bp per unit of |position change| at 1x (the engine's 2.0 + 4.5), reported at 1x, 2x, 3x. 10 slots, weight
  1 / max(10, n active). Newey-West lag 10, halves, top-10-day share, as in the engine. `DATA_PASS` here means the
  engine's `decide()` (2x net > 0, NW t >= 2, both 2x halves > 0). R549's top-10-day test is shown separately.
- Rate sign: positive means longs pay. Hyperliquid, Kraken (`relativeFundingRate`), Deribit (`interest_1h`), Lighter
  (`rate`/100, signed by `direction`), Extended (`f`) and dYdX (`rate`) are hourly fractions. Bitstamp, Aster are
  per-print fractions at 8 h (Aster HYPE 4 h). dYdX's unit was checked only by magnitude against the others.
- The 6.5 bp is flat for every pair. It is not each venue's own fee. Kraken's thin coins cost about 13.5-16.5 bp a side
  (`web_carry_new.md`), so for any pair with a Kraken leg read the 3x column and the break-even column.

### 3.2 Trial ledger (declared before any gap was computed)

Written to the scratch file at **2026-12-06 16:55:36 UTC**, after the venue listing check (all 10 coins listed on all
8 venues) and before any funding file was opened.

- **Venues (8):** Bitstamp, Hyperliquid, Kraken, Deribit, Lighter, Extended, Aster, dYdX.
- **Coins (10):** BTC ETH SOL XRP DOGE SUI ADA AVAX LINK HYPE.
- **All pairs:** 28. **Excluded as held or frozen: 8**:

  | Excluded pair | Why |
  |---|---|
  | Bitstamp + Hyperliquid | R549, R550, R551 (the brief) |
  | Hyperliquid + Kraken | R508, R509, R525, R533 |
  | Hyperliquid + Deribit | R519, R520, R525, R533 |
  | Kraken + Deribit | R525, R533 (floorless x floorless) |
  | Kraken + Aster | R511 (the 31 coins outside R508's table) and R512 forward |
  | Hyperliquid + Aster | R512 forward (three-venue book) |
  | Lighter + Hyperliquid | R288 |
  | Lighter + dYdX | R288 |

- **Tried: 20 pairs x 10 coins = 200 cells, plus 20 pair portfolios. Ledger size m = 220.**
- **Statistic:** NW t (lag 10) of the 2x daily net, one-sided p from the normal tail. Holm over m = 220 (all trials) is
  the headline. Holm over the 20 portfolios alone (m = 20) is shown because the cells are not what a trader would buy.
- **Not in the screen, with the reason:** Bitfinex (about 100 MB per coin-year of one-minute status rows, over budget; the lab holds
  it and R525/R533 cover its pairs with the old venues), OKX and Bitget (funding history about 3 months, not 12),
  Bybit (walled), Paradex (5-second ticks, about 6.3M rows per coin-year), Gate, KuCoin, MEXC (frozen pairs or excluded
  from France; the lab holds their funding), Binance (REST walled; archive pairs are frozen).
- **Added after seeing the first table, flagged as post hoc:** NW lag 30, a 30-day-block t (12 blocks, df 11), the
  net without the best 10 days, and a break-even cost multiple. Holm p from the lag-10 t stays the declared headline.
- **Window:** axis days 2025-12-06 .. 2026-12-05 (365 days; the first 14 trailing days come from 2025-11-22).

Coverage notes: all prints are in; Kraken funding starts 2025-12-03 (its signal starts about 2025-12-13); Deribit SUI
starts 2026-08-20 and HYPE 2026-06-17; Bitstamp ADA, AVAX, LINK start 2025-12-05 and HYPE 2026-03-04. Those late
listings give short overlaps (Deribit + Aster SUI 106 days, HYPE 170 days; Bitstamp pairs HYPE 276 days). Every cell
stayed in the ledger. All 200 cells had at least 60 overlap days, so none was dropped.

### 3.3 Mean funding by venue and coin (context, not a pair test)

Annualised mean of the daily funding sum, in percent, over the window. Late listings (Bitstamp HYPE, Deribit SUI and
HYPE) are averaged over the whole window including days before listing and are understated.

| Coin | Bitstamp | Hyperliquid | Kraken | Deribit | Lighter | Extended | Aster | dYdX |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BTC | 7.3 | 5.7 | 3.8 | 3.2 | 4.9 | 6.5 | 4.1 | -2.0 |
| ETH | 2.7 | 6.1 | 3.6 | 2.4 | 5.2 | 5.6 | 4.2 | -0.9 |
| SOL | 10.7 | 1.2 | 0.3 | 3.2 | 0.9 | 2.1 | 0.7 | -3.2 |
| XRP | -0.2 | 2.8 | 0.8 | 1.6 | 2.8 | 3.2 | 2.7 | -2.8 |
| DOGE | -2.1 | 5.4 | 1.8 | 1.3 | 7.8 | 6.5 | 4.7 | 1.7 |
| SUI | 6.0 | 4.7 | 0.2 | 0.6 | 5.5 | 6.5 | 7.5 | 0.4 |
| ADA | -9.9 | -2.4 | -2.6 | -4.1 | 1.6 | 3.8 | 6.1 | 0.3 |
| AVAX | -4.3 | 3.6 | -3.0 | -2.5 | 1.2 | 2.4 | 7.2 | 0.3 |
| LINK | -0.0 | 9.2 | 0.9 | 3.1 | 5.1 | 6.8 | 10.1 | 7.1 |
| HYPE | -1.7 | 9.6 | 6.7 | 8.5 | 7.5 | 7.1 | 3.5 | 5.5 |

Two structures stand out. Bitstamp is the outlier on alt coins (SOL +10.7, ADA -9.9, AVAX -4.3), so every pair with
a Bitstamp leg inherits that dispersion. dYdX is negative on BTC, ETH, SOL and XRP while everyone else is positive.
R519's note calls dYdX nearly dead, so its pairs are low-capacity (Hyperliquid + dYdX, Aster + dYdX, Extended + dYdX).

### 3.4 Results, economics (sorted by 2x NW t)

Net is per year on one-leg notional with all 10 slots active (the engine's convention), not a return on capital.
"Sign persistence" is the share of position days on which the realised gap had the position's sign. "Mean abs gap" is
the average over coins of |daily gap| x 365. "Break-even" is gross / cost-at-1x: the multiple of 6.5 bp at which the
net reaches zero. The rule-outcome label is the engine's: `DATA_PASS` as defined above, `PARTIAL` = not
`DATA_PASS` and 1x net > 0 (so a pair with a negative 2x net can still read `PARTIAL`). A top-10-day share above 1
(Kraken + dYdX) means the other days sum to a loss.

| Pair | Coins | Days | Net 1x | Net 2x | Net 3x | 2x halves (1st / 2nd) | 2x net without best 10 days | Top-10-day share of 2x | Days with a signal | Sign persistence | Mean abs gap (coin avg) | Break-even cost multiple | Rule outcome |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| Bitstamp + Aster | 10 | 365 | 9.21% | 8.14% | 7.08% | 8.80 / 7.48% | 7.39% | 0.09 | 100% | 89% | 14.9%/yr | 9.6x | DATA_PASS |
| Bitstamp + Kraken | 10 | 365 | 7.23% | 6.15% | 5.07% | 5.50 / 6.81% | 5.40% | 0.12 | 97% | 86% | 13.4%/yr | 7.7x | DATA_PASS |
| Bitstamp + Extended | 10 | 365 | 8.45% | 7.25% | 6.06% | 7.09 / 7.42% | 6.48% | 0.11 | 100% | 85% | 14.9%/yr | 8.1x | DATA_PASS |
| Bitstamp + dYdX | 10 | 365 | 8.43% | 7.18% | 5.94% | 5.37 / 9.01% | 6.24% | 0.13 | 100% | 84% | 15.0%/yr | 7.8x | DATA_PASS |
| Bitstamp + Lighter | 10 | 364 | 7.74% | 6.33% | 4.93% | 8.16 / 4.51% | 5.56% | 0.12 | 100% | 83% | 15.0%/yr | 6.5x | DATA_PASS |
| Bitstamp + Deribit | 10 | 365 | 6.35% | 5.25% | 4.14% | 4.26 / 6.25% | 4.35% | 0.17 | 99% | 84% | 15.0%/yr | 6.8x | DATA_PASS |
| Hyperliquid + dYdX | 10 | 365 | 3.97% | 2.66% | 1.35% | 1.38 / 3.95% | 2.22% | 0.17 | 100% | 82% | 10.4%/yr | 4.0x | DATA_PASS |
| Deribit + Aster | 10 | 365 | 2.65% | 1.59% | 0.54% | 1.60 / 1.59% | 1.14% | 0.28 | 100% | 83% | 10.2%/yr | 3.5x | DATA_PASS |
| Aster + dYdX | 10 | 365 | 3.25% | 1.69% | 0.13% | 1.31 / 2.06% | 1.24% | 0.27 | 100% | 84% | 10.0%/yr | 3.1x | DATA_PASS |
| Extended + dYdX | 10 | 365 | 3.66% | 1.97% | 0.28% | 0.31 / 3.63% | 1.48% | 0.25 | 100% | 80% | 10.9%/yr | 3.2x | DATA_PASS |
| Deribit + Extended | 10 | 365 | 2.13% | 0.88% | -0.37% | 0.38 / 1.38% | 0.39% | 0.56 | 100% | 80% | 10.6%/yr | 2.7x | PARTIAL |
| Deribit + dYdX | 10 | 365 | 2.59% | 1.16% | -0.27% | 0.48 / 1.85% | 0.57% | 0.51 | 100% | 77% | 10.8%/yr | 2.8x | PARTIAL |
| Kraken + Extended | 10 | 365 | 1.78% | 0.41% | -0.95% | 0.12 / 0.70% | 0.05% | 0.87 | 94% | 81% | 8.5%/yr | 2.3x | PARTIAL |
| Kraken + dYdX | 10 | 365 | 2.05% | 0.27% | -1.52% | -0.23 / 0.77% | -0.16% | 1.59 | 97% | 75% | 10.1%/yr | 2.1x | PARTIAL |
| Kraken + Lighter | 10 | 364 | 1.29% | -0.05% | -1.39% | 0.92 / -1.03% | -0.33% | n/a (2x net ~ 0 or < 0) | 92% | 78% | 8.5%/yr | 2.0x | PARTIAL |
| Deribit + Lighter | 10 | 364 | 1.38% | -0.14% | -1.65% | 0.62 / -0.89% | -0.61% | n/a (2x net ~ 0 or < 0) | 99% | 75% | 10.9%/yr | 1.9x | PARTIAL |
| Lighter + Aster | 10 | 364 | 0.61% | -0.55% | -1.71% | -1.42 / 0.32% | -0.75% | n/a (2x net ~ 0 or < 0) | 93% | 78% | 5.8%/yr | 1.5x | PARTIAL |
| Lighter + Extended | 10 | 364 | 0.37% | -0.92% | -2.21% | -1.41 / -0.43% | -1.12% | n/a (2x net ~ 0 or < 0) | 94% | 73% | 6.7%/yr | 1.3x | PARTIAL |
| Hyperliquid + Extended | 10 | 365 | 0.45% | -0.90% | -2.25% | -0.82 / -0.98% | -1.10% | n/a (2x net ~ 0 or < 0) | 97% | 75% | 6.4%/yr | 1.3x | PARTIAL |
| Extended + Aster | 10 | 365 | 0.10% | -1.23% | -2.55% | -1.40 / -1.05% | -1.42% | n/a (2x net ~ 0 or < 0) | 88% | 74% | 6.0%/yr | 1.1x | PARTIAL |

### 3.5 Results, inference

Holm columns use the lag-10 NW t as declared. The block-t Holm is a post hoc, more conservative check: the daily net
of a 14-day trailing rule is autocorrelated well past 10 lags, so lag 10 is optimistic.

| Pair | NW t lag 10 (2x) | NW t lag 30 | 30-day-block t | Blocks > 0 | p raw (one-sided) | Holm, m = 20 | Holm, m = 220 | Cells with Holm(220) < 0.05 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bitstamp + Aster | 7.24 | 4.65 | 4.47 | 12/12 | 2.3e-13 | 4.7e-12 | 5.1e-11 | 7 |
| Bitstamp + Kraken | 6.29 | 4.21 | 4.19 | 11/12 | 1.6e-10 | 3.1e-09 | 3.5e-08 | 4 |
| Bitstamp + Extended | 6.20 | 4.05 | 3.90 | 12/12 | 2.8e-10 | 5.1e-09 | 6.1e-08 | 5 |
| Bitstamp + dYdX | 5.98 | 3.99 | 3.83 | 9/12 | 1.1e-09 | 1.9e-08 | 2.5e-07 | 2 |
| Bitstamp + Lighter | 5.42 | 3.64 | 3.50 | 10/12 | 2.9e-08 | 4.7e-07 | 6.2e-06 | 4 |
| Bitstamp + Deribit | 5.26 | 3.50 | 3.29 | 9/12 | 7.2e-08 | 1.1e-06 | 1.5e-05 | 4 |
| Hyperliquid + dYdX | 4.85 | 3.61 | 3.60 | 9/12 | 6.1e-07 | 8.5e-06 | 1.3e-04 | 0 |
| Deribit + Aster | 3.87 | 3.09 | 3.56 | 9/12 | 5.4e-05 | 7.0e-04 | 0.011 | 0 |
| Aster + dYdX | 3.29 | 2.63 | 2.52 | 10/12 | 5.0e-04 | 0.006 | 0.088 | 2 |
| Extended + dYdX | 2.64 | 1.95 | 1.82 | 7/12 | 0.004 | 0.046 | 0.679 | 1 |
| Deribit + Extended | 1.90 | 1.99 | 2.16 | 8/12 | 0.029 | 0.287 | 1.000 | 0 |
| Deribit + dYdX | 1.89 | 1.53 | 1.56 | 9/12 | 0.030 | 0.287 | 1.000 | 0 |
| Kraken + Extended | 0.69 | 0.50 | 0.56 | 4/12 | 0.245 | 1.000 | 1.000 | 0 |
| Kraken + dYdX | 0.57 | 0.54 | 0.72 | 7/12 | 0.284 | 1.000 | 1.000 | 0 |
| Kraken + Lighter | -0.11 | -0.08 | 0.03 | 6/12 | 0.543 | 1.000 | 1.000 | 0 |
| Deribit + Lighter | -0.27 | -0.22 | -0.11 | 4/12 | 0.606 | 1.000 | 1.000 | 0 |
| Lighter + Aster | -1.63 | -1.37 | -1.16 | 5/12 | 0.948 | 1.000 | 1.000 | 0 |
| Lighter + Extended | -2.63 | -2.20 | -2.10 | 4/12 | 0.996 | 1.000 | 1.000 | 0 |
| Hyperliquid + Extended | -2.66 | -2.23 | -1.88 | 4/12 | 0.996 | 1.000 | 1.000 | 0 |
| Extended + Aster | -4.97 | -5.40 | -7.17 | 0/12 | 1.000 | 1.000 | 1.000 | 0 |

- **Pair portfolios passing Holm at 0.05:** 10 of 20 with m = 20; 8 of 20 with m = 220 (the six Bitstamp pairs, plus
  Hyperliquid + dYdX and Deribit + Aster). With the block t (df 11), 8 of 20 pass Holm at m = 20: the six Bitstamp
  pairs, Hyperliquid + dYdX and Deribit + Aster (p 0.009-0.047). Bitstamp + Deribit is the marginal one (0.047).
- **Cells:** 200 tested, 133 with positive 2x net, 64 with raw NW t >= 2, **29 with Holm (m = 220) below 0.05**:
  Bitstamp + Aster 7 (ETH, XRP, DOGE, ADA, AVAX, LINK, HYPE), Bitstamp + Extended 5, Bitstamp + Kraken 4 (ETH, ADA, LINK,
  HYPE), Bitstamp + Deribit 4, Bitstamp + Lighter 4, Bitstamp + dYdX 2, Aster + dYdX 2 (SUI t 6.73, AVAX 4.37),
  Extended + dYdX 1 (SUI). Every surviving cell belongs to a pair with a Bitstamp leg or to Aster + dYdX or Extended + dYdX. No BTC cell survives in any pair.
- **Losers are informative.** Extended + Aster is significantly *negative* (t -4.97, 0 of 12 blocks positive):
  the trailing rule loses on that pair because the gap flips sign faster than 14 days. Lighter + Extended and
  Hyperliquid + Extended are also negative at 2x. Pairs among the hourly venues (Kraken, Deribit, Lighter,
  Extended, Hyperliquid) have a mean absolute gap of 6-11%/yr, but the trailing sign keeps little of it after cost.

### 3.6 What this does and does not say

1. **Six of the top eight are one bet.** The Bitstamp pairs differ only in the second leg, and Bitstamp's funding is
   the outlier on alts (3.3). Holm is valid under any dependence, but ranking six near-copies as six findings would be
   wrong. The independent evidence is: Bitstamp is far from the rest, in a stable sign, and the other venues
   are close to each other.
2. **Bitstamp's unit and formula are unverified.** R549 documents it; if the printed unit were wrong by a constant, the
   level of every Bitstamp pair would move and the sign rule would still pick the sign, but net would not be comparable.
3. **No price leg.** R550 found the Bitstamp-Hyperliquid price leg adds about +1 point with t 0.72, so funding was not
   given back there. Nothing here tests that for Kraken, Aster, Extended, Lighter, Deribit or dYdX.
4. **Costs are flat 6.5 bp.** With a Kraken leg at about 17 bp per unit of change (2 + 15, an assumption from
   `web_carry_new.md`, about 2.6x), the arithmetic from the table gives Bitstamp + Kraken about +5.5%/yr on one-leg
   notional, which is about +2.7%/yr on two-leg capital at 1x margin and about +5.5% at 2x leverage per leg, against the
   4.13% bill. R550's own capital read was +0.19 points over the bill at 1x for Bitstamp-Hyperliquid, so the same
   conclusion applies: a steady payer that needs leverage, not an unlevered beat of cash.
5. **Same year as R549/R550.** The window 2025-12-06 .. 2026-12-05 overlaps R549/R550 almost completely. This is a
   second look at the same year with other counter-venues, not an independent confirmation.
6. **France.** Pairs where both legs are on venues the file or the brief puts within reach: **Bitstamp + Kraken**
   (both MiFID venues; Kraken EEA derivatives and Bitstamp by Robinhood EU) and Bitstamp + Deribit. Hyperliquid + dYdX,
   Deribit + Aster and the Extended and Aster pairs rest on venues whose French status the file does not establish
   (Aster "terms do not name France", dYdX terms not checked, Extended unknown). Bitstamp + Lighter uses a venue not excluded by its
   terms (29 Dec 2025) but with no authorisation.
7. **Suggested next step (not done here, not registered):** a Bitstamp + Kraken sibling of R549/R551 with Kraken's
   measured book costs (R513-R514 machinery) and Kraken price legs, forward from 2026-12-07 like R551. It is the only
   top pair whose two legs are both regulated and reachable under the brief.

## 4. Proposed tests (up to 5, none registered)

Each was checked against `registry/methods.csv` and `rounds.csv`. Probe evidence is in 2 and 5. Priors are my own
estimates before any test.

### T1. Spot-BTC-ETF flows and the 16:00 New York fix (unblocks M304 and M514; duplicate in purpose, new in data)

- **Endpoint:** `GET https://farside.co.uk/bitcoin-etf-flow-all-data/` (200, 876 KB). The table has one row per US
  trading day, one column per ETF, plus Total. The same site lists ETH, SOL and HYPE ETF pages.
- **History:** 2024-01-11 .. 2026-12-04, about 730 trading days.
- **Duplicate check:** M304 (QUEUED, "N daily US spot-ETF net flows") and M514 (BLOCKED, "Farside returned 403")
  exist. This proposal changes only the data status. `reader_etf_e1.md` already has the design.
- **Design:** regress the 15:00-16:00 New York BTC perp return on the same-day Total flow (sign and size), then the next
  day's return on today's flow (M514). Same-day flow is not known before 16:00, so the first test is a mechanism test.
- **Null:** circular shift of the flow series by 20 or more trading days (2,000 shifts) and the same regression on the
  other 23 hours; 2021-2023 as a pre-ETF placebo for the hour.
- **Kill:** Holm p > 0.05 over {same-day, next-day} x {fix hour, next 3 hours}, or opposite signs in the two halves, or
  an effect below 5 bp per day net of the lab's taker cost.
- **Prior:** 0.08. Cost: one page, about 10 requests for all four asset pages.

### T2. Hyperliquid account map: where do the big accounts liquidate? (open question P1)

- **Endpoints:** `GET https://stats-data.hyperliquid.xyz/Mainnet/leaderboard` (Range works; first rows carry
  `ethAddress`, `accountValue`) for the address list; `POST https://api.hyperliquid.xyz/info
  {"type":"clearinghouseState","user":"0x..."}` for each address (public, 359 bytes for a flat account; positions and
  `liquidationPx` per the docs scout); `metaAndAssetCtxs` for open interest and mid; `userFills` for fills (300 KB read
  cap hit for one top address, so history is long).
- **History:** none on request. Point-in-time snapshots only, so a recorder is needed. 300 addresses hourly is 300
  requests per hour, about 0.08 per second.
- **Duplicate check:** `scout_hl_liquidations.md` C1 says no documented type lists users or liquidation prices, so
  the premise was "not established". This route is: leaderboard gives addresses, `clearinghouseState` gives positions.
  M065 (top-trader persistence) is about returns, M435 about Bybit liquidation prints. No method uses account state.
- **Design:** per coin and hour, `L` = notional of tracked accounts whose liquidation price lies within 1, 2 or 3% of the
  mid. First stop rule: tracked open interest below 20% of the coin's open interest means stop. Then regress
  |next 1 h and 4 h return| and signed continuation on `L`, controlling for trailing realised volatility.
- **Null:** stale-map null. Use the snapshot from 24 hours earlier in place of the current one, keeping coverage and
  distances, plus a permutation of liquidation distances across coins within the hour.
- **Kill:** after 30 days and 10 coins, Holm p > 0.05 over 3 distances x 2 horizons, or the stale map does as well, or
  coverage under 20%.
- **Prior:** 0.10. Honest: R206, R252, R303 killed proxies on traded prices; this is the first test on actual account state.

### T3. Kraken Futures analytics: positioning, concentration and liquidations on about 200 products

- **Endpoints:** `GET https://futures.kraken.com/api/charts/v1/analytics/{PF_XBTUSD,...}/{open-interest,
  liquidation-volume,long-short-info,top-traders,cvd}?interval=86400&since=&to=`. Fields seen: `liquidation-volume`
  (one series), `long-short-info` (`longCount`, `shortCount`, `longPercent`, `shortPercent`, `ratio`), `top-traders`
  (`top20Percent`), `cvd` (`buy_volume`, `sell_volume`, `cvd`), `open-interest` (OHLC).
- **History:** OI daily >= 2023-07 (a 1,500-day request is empty, 1,250 days returns rows); liquidation-volume and
  long-short-info daily >= 2024-03-12 (1,000-day probe; deeper not tried). Hourly works for 3 days (deeper not tried).
- **Duplicate check:** no use of `analytics` anywhere in the repo. Related nulls: M001/R234 (Binance top-trader ratios),
  M048/R205 (Gate and OKX Rubik), M140/R206 (Gate liquidation fade), M176/R252 (OI-drop cascade). New fields:
  Kraken's `top20Percent` and a liquidation series on a venue the owner can plausibly reach.
- **Design:** a panel of Kraken products, daily. Features: liquidation-volume / OI, change in `longPercent`, change in
  `top20Percent`. Targets: next 1- and 3-day return and next-day high-low range of the same product. Fit the
  pooled panel with product fixed effects and coin-day clustered errors.
- **Null:** circular shift of each feature within product by 30 days or more (2,000 shifts), then the same panel fit.
- **Kill:** Holm p > 0.05 over 3 features x 2 targets x 2 horizons (12), or sign flip across halves, or the effect under
  5 bp per day.
- **Prior:** 0.05 for direction, 0.20 for volatility. Cost: about 1,000 requests, 17 minutes at 1 per second.

### T4. Bitfinex margin positioning and the public liquidation feed

- **Endpoints:** `GET https://api-pub.bitfinex.com/v2/stats1/pos.size:1h:{tBTCUSD,tETHUSD,...}:{long|short}/hist?start=&end=
  &limit=10000&sort=1`; `GET https://api-pub.bitfinex.com/v2/liquidations/hist?start=&end=&limit=500&sort=1` (rows:
  `["pos", id, ms, null, symbol, amount, base_price, null, is_match, is_market_sold, null, price_acquired]`).
- **History:** both return rows for 2022-01 and for 2025-01; both are empty for 2019. First date not pinned.
- **Duplicate check:** `grep` for `pos.size` and `liquidations/hist` finds nothing. M293 uses Bitfinex spot volume. R507,
  R524, R533 use Bitfinex funding. No margin-position or liquidation test exists.
- **Design:** long share = long / (long + short) in hourly bars, z-scored on a trailing 30 days. Test next 24 h and 72 h
  Binance perp return (one-sided: crowded longs predict weakness), then the opposite sign as the declared alternative.
  Add signed liquidation notional per hour as a reversal feature.
- **Null:** circular shift (30 days or more, 2,000 shifts) and a placebo on 2022-2023 only.
- **Kill:** Holm p > 0.05 over 2 targets x 2 horizons x 2 signs, or half-sample sign flip, or under 5 bp per day.
- **Prior:** 0.05. Cheap, long (about 5 years), and a classic that the lab has not run.

### T5. Hyperliquid HIP-4 binary outcomes against a digital-option price (measurement first)

- **Endpoints:** `POST https://api.hyperliquid.xyz/info {"type":"outcomeMeta"}` (99 KB: **305 outcomes**, 103
  `binaryPrice`, 27 `scalarPrice`, sports and question markets, 4 deployers; descriptions encode the underlying perp,
  threshold and expiry, for example "BTC 5-minute candle close, threshold 46620, time 20261206-1710");
  `candleSnapshot` with coin `"#" + (10 x outcome + side)` (1h returned 136 bars for outcome 53892); `recentTrades`
  (10 trades with buyer and seller addresses); `l2Book`; underlying `candleSnapshot BTC 1m`;
  Deribit `get_volatility_index_data` (DVOL) for sigma.
- **History:** live markets only; the long-dated ones have about 30 days of bars, the 5-minute series live minutes.
  Whether settled markets keep their candles is not verified. A recorder is required.
- **Duplicate check:** no HIP-4 or outcome method in `methods.csv`. `room_20261204/web_outcome_rwa.md` candidate A1
  (maker side, about EUR 500 a year at P 0.15) is a trading lane. This is the measurement before it. France: that file
  records ESMA's 3 July 2026 binary-option statement and an unread primary terms page, so this is paper only.
- **Design:** record `outcomeMeta`, every `binaryPrice` book and the settlement (from the underlying 1-minute
  candle). Model price = N(d2) with sigma = DVOL (and a 1h realised-volatility alternative), zero drift. Compare
  calibration (Brier and reliability) of the market against the model, and the expected value of buying the side priced
  more than fee + half-spread below the model.
- **Null:** the market is calibrated (slope 1, EV 0 at best-ask pricing); stale-sigma alternative (sigma from 24 h earlier).
- **Kill:** after 300 settled outcomes, EV per contract <= 0 at best-ask pricing, or t < 2, or the effect vanishes under
  the stale-sigma model, or the sign flips between halves.
- **Prior:** 0.10. Cost: one call per five minutes plus books.

## 5. Findings that bear on existing lab claims

### 5.1 Farside answers 200 today

`M514` and `docs/LESSONS.md:261` record "Farside 403" and treat the ETF flow table as unobtainable; `reader_etf_e1.md`
records one `curl` that got 403. Four requests from this client (three probes and one saved copy) returned 200 and the full
table. The client string differs. I did not test why and did not attempt to defeat a block. If the earlier 403 came from
the default `curl` string, the wall is a user-agent filter and the block can lift again.

### 5.2 `history.deribit.com` option trades look shorter than `data/deribit_trades`

One-day windows with `count=2`, `kind=option`, BTC: rows for 2026-09-01, 2026-03-01, 2025-06-01, 2025-01-01; **empty**
for 2024-10-01, 2024-06-01, 2022-05-01 and 2019-07-01 (with and without `include_old=true`, `sorting=asc`). The lab holds
2016-11..2026-09 (232 MB, `data/deribit_trades`), fetched on 2026-10/11 with the same URL. Either the host's retention
changed or my windows are not representative. If it changed, `data/deribit_trades` cannot be rebuilt and deserves a
second copy. This is a probe, not a verified loss. One request for a 2024-11 and a 2024-12 window would pin the date.

### 5.3 Coinbase International's API host now serves Deribit's web app

All six requests to `api.international.coinbase.com` ended on `https://www.deribit.com/` with HTML. This fits the
Deribit-Coinbase merger noted in `web_carry_new.md` C4. Any lane that planned a Coinbase International funding feed
should use Deribit's API instead.

### 5.4 Bybit and Binance funding without Bybit or Binance

See 2.5. Both are walled here (Bybit 403, Binance 451), and both are visible live through Hyperliquid and Lighter. The
lab's forward carry lanes get Binance legs from monthly archives that publish after a lag; a live Binance rate from
`predictedFundings` closes that lag for signal construction, not for settlement.

### 5.5 Other small facts

- Kraken's funding history begins 2025-12-03 for every coin tried, a one-year rolling window.
- OKX's funding API and Bitget's reach back about 3 months. Neither can support a 12-month screen without a recorder.
- Gate's REST funding and `contract_stats` stop at 180 days; the lab's S3 archive is the only deep source.
- Bitfinex `pos.size`, `liquidations/hist`, Kraken `analytics` and Hyperliquid `outcomeMeta` are new to the lab.
- ALFRED vintages (`vintage_date=`) are reachable: `data/macro` holds the latest vintage only, so a point-in-time macro
  panel is possible for the macro lanes (M290).

## 6. Reproduction and hygiene

- Probe files (`probe.py`, three follow-up probes) and the screen (`screen.py`, `pull.py`) lived under
  `/projects/sandbox/.scratch/axisE/` and were deleted at the end. Settings that matter for re-running: UA string in
  section 1; funding pulls 2025-11-20 .. 2026-12-06 exclusive; Bitstamp `until_timestamp` paging; Hyperliquid 500-row
  `startTime` paging; Kraken one call per product; Deribit 30-day windows; Lighter 700-hour windows; Extended and dYdX
  paging back from the end; Aster 1,000-row forward paging.
- `scripts/run_bitstamp_gap.py` was imported with bytecode writing off; no file in the repository was written except
  this one.
- `git status` showed untracked `lab/evidence.py`, `lab/rent.py`, `lab/switching.py`, `tests/test_rent.py` and
  `tests/test_switching.py` during the session. They are not mine (other axes).
