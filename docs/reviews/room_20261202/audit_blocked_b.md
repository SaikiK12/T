# Audit B: BLOCKED methods vs data the lab now holds (2026-12-02)

Scope: 59 methods from the batch. Sources: `registry/methods.csv` (line numbers in brackets), `registry/rounds.csv`, the folders under `data/` (ls and column lists only), and `docs/provenance/*.json` heads.

Summary: no row is fully RESOLVED. Several are PARTLY. Four are ALREADY TESTED (M427, M451, M462, M463). Many blockers are specifications, not data, so the data is held but the verdict stays STILL BLOCKED.

Key caveats:
- `docs/provenance/binance_options.json` and `docs/provenance/unlocks.json` name `data/binance_options` and `data/unlocks`. Neither folder is present under `data/` (checked with ls). Their content is unverified. Treat any row that relies on them as unclear until the folder is restored.
- `docs/provenance/rawtape.json` says market rows exist only 13:00-17:00 UTC, recorded 2026-10-28 to 2026-11-06. Any test on rawtape is about 10 days and 4 hours a day.
- Rows M279 and M280 cite `data/news`, which is absent. The held feeds are `recorders/notices` and `events/listings`.

## Table

id | method | blocker as the row states it [methods.csv line] | data now held that could resolve it | verdict | cheapest next step
---|---|---|---|---|---
M220 | COT z>2 to FX/index futures | "N CFTC history zips (small)" [221] | `macro/cot_crypto.parquet`: CFTC COT for crypto markets only (BTC, ETH; t 2017-12 to 2026-11). No FX or index market | STILL BLOCKED | fetch CFTC legacy zips for FX and index codes; the crypto parser can be reused
M221 | London 4 pm fix, month-end | "N Dukascopy 1m (phase 2)" [222] | none. `rawtape/fx` holds only USDCUSDT | STILL BLOCKED | none
M227 | Queue-aware maker execution | "no queue-position history" [228] | `tape/mexc/book` (from 2026-10-21) and `recorders/mexc_ticker`: public depth only | STILL BLOCKED | queue position needs a private order feed
M229 | Book levels vs chart levels | "Needs price-level book history; hourly depth bands cannot place levels." [230] | `rawtape/rpibook`: Binance price-level depth (b0p, b0n, b1p ...), 2026-10-28 to 11-06, 13:00-17:00 UTC only | PARTLY | freeze the chart-level rule first; then test on the rpibook window
M279 | Headline reaction family | "headline history cannot be backfilled with honest times" [254] | `recorders/notices/binance_news.csv` (4484 rows), `binance_listing.csv` (2293), `binance_delisting.csv` (446); first_seen 2026-10-20 to 2026-11-06. These are exchange announcements, not Fed, SEC or ETF headlines | PARTLY | classify the Binance feed as a proxy; macro headlines are still unrecorded; no read before about 90 days
M280 | Other venues' listing notices | "OKX's API keeps about 100 recent listing notices, so no archive" [255] | `events/listings/events.csv`: OKX `new` 6 events (2026-11-04 to 11-06), 537 baseline; polls from 2026-11-02. Upbit and Bybit not held | PARTLY | keep the OKX poll running and count events forward
M291 | Polymarket "No" bias | "N Polymarket price history (public gamma and CLOB APIs)" [263] | none | STILL BLOCKED | none found
M312 | AI-agent council forward lane | "N: needs an LLM API key (a credential, owner only)" [284] | none | STILL BLOCKED | owner's key
M284 | Relative value across IV surface | "option chains/surfaces (DVOL is not a surface)" [298] | BTC and ETH only. `deribit_trades/{BTC,ETH}/flow` (monthly 2022-01 to 2026-10; per-strike, expiry, cp, iv, premium). `recorders/deribit_chain` snapshots (mark_iv) 2026-10-21 to 11-06. No SPX or equity surface | PARTLY | build a BTC or ETH surface from one deribit_chain snapshot; pair rule, richness threshold and costs are still missing
M235 | QQQ GEX reclaim with premium | "GEX sign/vendor, call-premium and imbalance metrics, VAL construction ... are absent" [299] | `data/squeezemetrics`: daily DIX and GEX, 2011-05-02 to 2026-11-05 (provenance `squeezemetrics.json`). The vendor GEX sign is now held. Intraday premium is not | PARTLY | test the daily GEX sign with the R539 method before any intraday rule
M236 | Equity-option dispersion | "synchronized index/component option chains" [300] | `data/cboe`: VIX family, SKEW, VXN, VXD, RVX index vol only. No constituent chains | STILL BLOCKED | none
M237 | SPX 0DTE spread scalping | "contract selection, GEX source, entry, stop, target, size and multi-leg costs are unspecified" [301] | daily GEX held. No intraday SPX chains. `databento/opra_tsla` is one TSLA day (2026-11-13) | STILL BLOCKED | none; specification gap
M238 | Footprint imbalance, CVD divergence | "exact zone, imbalance math, trigger, exit, cost and crypto portability are unknown" [302] | signed Binance trades: `rawtape/btrade` (since 2026-10-28) and `tape/binance/trades` | STILL BLOCKED | rule specification first; data window is short
M239 | Cross-venue executable-depth arbitrage | "no authenticated matched fills/account/session" [303] | `rawtape/bbo`, `kbook`, `ktrade` (Binance and Kraken, 2026-10-28 to 11-06); R316/R318 depth snapshots | PARTLY | depth walk on the window; fill and account ledger still missing
M240 | Passive cross-venue maker or stale-price entry | "Needs order lifecycle, queue priority, cancel/replace, adverse selection" [304] | venue OHLC and depth. No queue position | STILL BLOCKED | none
M241 | Cross-exchange perp pair (price and funding) | "no synchronized venue books/fills" [305] | funding histories for about 12 venues: `data/fundingRate` (Binance), `mexc_hist`, `okx_xperp`, `gate_hist`, `kucoin_hist`, `bitfinex_hist`, `lighter_hist`, `hyperliquid`, `dydx_hist`, `aster_hist`, `kraken_hist`, `bithumb_hist`. `recorders/funding_board` (interval_h) 2026-10-20 to 11-06 | PARTLY | funding-only pair test on the held histories; books still missing
M242 | Concentrated-liquidity AMM selection | "point-in-time pool fee/liquidity and chain-cost history" [306] | `recorders/dex_prices` (price snapshots 2026-10-21 onward), `macro/defi_tvl`, `dex_volume` (aggregates). No pool fee or liquidity series | STILL BLOCKED | pool history from chain or subgraph
M243 | CEX/DEX spot XEMM | "synchronized DEX LP state and CEX hedge fills" [307] | as M242. No LP state | STILL BLOCKED | none
M245 | Bollinger perp mean reversion | "Band/vol thresholds, DCA schedule, leverage, funding, barriers, fills and liquidation accounting are missing" [309] | `data/klines_1h` (held) | STILL BLOCKED | data held; write the parameters first (specification)
M246 | Multi-horizon directional portfolio | "Regression target/windows, MA horizons, signal weights, entry/exit" [310] | `data/klines_1h` (held) | STILL BLOCKED | specification (data held)
M247 | Same-venue triangular arbitrage | "provide no venue, latency, depth, stale-quote, leg-failure, inventory or withdrawal rule" [311] | `rawtape/bbo` for several Binance pairs (2026-10-28 to 11-06) | STILL BLOCKED | pick three legs and the rule; the window is short
M248 | Put-call parity arbitrage | "No option-chain history is held." [312] | `deribit_trades/{BTC,ETH}/flow` (put and call per strike and expiry, index_price, 2022-01 to 2026-10) and `recorders/deribit_chain` (2026-10-21 onward). Trade prints, not quotes. `binance_options` named in provenance but folder absent | PARTLY | BTC or ETH parity on flow prints as a pilot; confirm `binance_options` before use
M249 | Volatility-regime structures | "option chains, implied/realized volatility and executable multi-leg fills" [313] | Deribit IV from `flow` (2022 to 2026); `data/cboe` VIX family and SKEW; `binance_options` bvol (folder absent) | PARTLY | BTC or ETH IV percentile from the flow; multi-leg fills still missing
M250 | Synthetic-spot trend | "no MEXC contract mapping, funding settlement, delay, universe, turnover" [314] | Binance matched spot and perps: `data/spot_1h` (482 pairs, owner example), `klines_1h`, `fundingRate`, `premiumIndexKlines_1h` | PARTLY | Binance-only version first; MEXC still missing
M251 | Term-structure and momentum ranking | "point-in-time dated-futures term structure and cross-sectional prices" [315] | `data/coinm_1h` (273 files, dated quarterly contracts, coverage in `coinm_1h.json`) and `coinm_1h_v2` (partial) | PARTLY | Binance coin-M dated term structure for the altcoin set; MEXC dated not held
M400 | MEXC margin-increase short | "point-in-time MEXC notices and before/after margin tiers" [316] | `events/listings`: about 17 MEXC `max_lev` change events with timestamps (e.g. 2021-03-30 HOT_USDT 50 to 20); `mexc/contracts` snapshots 2026-10-19 to 11-04. No margin tier rates | PARTLY | build the event list from max_lev changes; tier rates still missing
M401 | MEXC tick-size reduction | "historical grid vintages and synchronized order books/trades" [317] | `events/listings` tick change: KOR_USDT 0.0001 to 1e-05 on 2026-11-04 04:47 UTC; `mexc/contracts` vintages; `tape/mexc/book` and `trades` from 2026-10-21 | PARTLY | one-event study; sample is tiny
M282 | MEXC funding-frequency notice | "prospective first-seen MEXC notices and rate/cycle/cap vintages" [318] | `recorders/mexc_ticker` with f_collectCycle, f_maxFundingRate, f_minFundingRate from 2026-10-20. No notice archive | PARTLY | cycle and cap vintages forward; notices not archived
M283 | Dynamic Breakout II | "complete source mechanics unresolved" [319] | daily OHLC derivable from `klines_1h` (held) | STILL BLOCKED | specification (pin the rule)
M402 | Tick-basis two-leg mean reversion | "original ES/SPY BBO and asset list; MEXC per-second recorder is not millisecond history" [320] | `databento/es_1h` is hourly only. No ES or SPY BBO | STILL BLOCKED | none
M404 | Prior-session POC reaction | "Exact mechanics/thresholds and eligible synchronized inputs missing" [322] | `klines_1m` (Binance USD-M 1m) and `tape/binance/trades`. R290 related null, not an exact test | STILL BLOCKED | specification; a Binance version is possible
M405 | Prior-close value-area excursion | same as M404 [323] | as M404 | STILL BLOCKED | as M404
M406 | Value-area breakout with pullback | same as M404 [324] | as M404 | STILL BLOCKED | as M404
M407 | Two-successive-POC bias | same as M404 [325] | as M404 | STILL BLOCKED | as M404
M408 | Stateful value-area reversal | same as M404 [326] | as M404 | STILL BLOCKED | as M404
M411 | OU double optimal stopping | "executable OU spread,borrow,margin and stopping contract unverified" [329] | paired hourly caches (`klines_1h`) | STILL BLOCKED | the contract, not data; define costed boundaries
M427 | Cross-venue selective maker (CVSPM) | "Recording from 2026-10-28 19:10 UTC" [333] | `data/hft` (100 ms) | ALREADY TESTED | R367 (2026-10-28) INCONCLUSIVE: 1 usable day of 3 needed. Rerun needs more days
M428 | Anticipatory post-only queue capture (Hyperliquid) | "No order-level flow: placements and cancels are not on the public channels recorded." [334] | none. Feed latency 310-480 ms is structural | STILL BLOCKED | none
M433 | Arrival-state maker simulation | "Needs M430 and M431 to survive first" [339] | `data/rawtape` (arrival-ordered book and trades; 2026-10-28 to 11-06, 4 hours a day) | STILL BLOCKED | upstream dependency; data is held, so run M430 and M431 on rawtape first
M445 | USDA WASDE surprise vector (wheat) | "Blocked on price data (CBOT wheat or a 24/7 proxy) and on a consensus source" [351] | CBOT wheat settlements: `databento/cmeterm_v3/settle_ZW.csv` (ZW.n.0/1/2, 2010-06-07 to 2026-10-30, stat_type 3). WASDE and consensus not held | PARTLY | settles resolve the price leg; find a legally usable consensus source
M446 | 0DTE SPX option flow | "Needs OPRA option trades or a vendor; not bought." [352] | `databento/opra_tsla`: one TSLA day (2026-11-13), no SPX | STILL BLOCKED | owner's data purchase
M448 | MNQ intraday noise-band momentum | "None for CME MNQ or NQ." [354] | no NQ or MNQ in databento settle files (grep of manifests). Binance QQQUSDT and SPYUSDT 1m perps as proxy in `commodity_perps/bnagg` | STILL BLOCKED | proxy test only, labelled as a proxy
M450 | Second-stage drift in 6E or M6E | "No CME FX data and no 24/7 euro perp with history is held." [356] | none. No 6E in databento settles | STILL BLOCKED | none
M451 | Closing momentum after macro | "Needs options open interest or flow by strike (OPRA or a vendor)" [357] | SqueezeMetrics GEX (`data/squeezemetrics`) and `databento/es_1h` | ALREADY TESTED | R539 (2026-12-02, REGISTERED, not yet run) uses SqueezeMetrics GEX. Nothing to add until R539 runs
M452 | Prop-firm wrapper arithmetic | "No strategy with a positive net edge exists in the lab to feed it" [358] | none. `lab/propfirm.py` simulator exists | STILL BLOCKED | the blocker is a strategy, not data
M462 | Lighter BRENTOIL index roll steps | "Next window 2026-11-06..11-12" [369] | `data/lighter_index/BRENTOIL` (2026-11-03 to 11-06, 4 days); `commodity_perps/hlctx` (Hyperliquid xyz oracle, from 2026-10-28) | ALREADY TESTED | R389 ABANDONED 2026-11-09 with 0 traded steps. No result
M463 | Ex-dividend funding mismatch | "Audit first, 0 trials" [370] | `data/fundingRate` Binance atoms (71 rows, 50 symbols, 2026-05 to 09); `mexc_tradfi` funding | ALREADY TESTED (partly) | R537 (2026-12-01, REGISTERED, not yet run) tests trade.xyz premium around ex-dates. The Binance, Bitget, Hyperliquid and OKX audit of M463 is still unrun
M466 | Hyperliquid vault persistence | "Needs the owner's yes for the ~300 MB pull" [373] | none | STILL BLOCKED | owner's yes
M467 | Lighter account winner persistence | "owner's yes or a thinner sample" [374] | none at account level | STILL BLOCKED | owner's yes
M489 | Atomic same-chain stablecoin-WETH round trips | "No reserve/gas/profit statistic, blinded economic test" [396] | none. R425 did source integrity only | STILL BLOCKED | pull pool reserves for the named pools (R425 names it)
M491 | Crypto ETP premium or discount to NAV | "No free intraday ETP quote or iNAV source identified" [398] | none | STILL BLOCKED | none found
M494 | Index reconstitution flow | "Constituent change history and announcement dates not held" [401] | none. `events/listings` covers exchange listings, not index events | STILL BLOCKED | none
M495 | Deribit block RFQ as patient maker | "N RFQ requests and losing quotes" [402] | `deribit_trades/{BTC,ETH}/blocks` (block prints with direction, iv, 2022-01 to 2026-10). RFQ requests not held | PARTLY | block-print flow is held; RFQ request flow is not
M496 | Injective frequent batch auction maker | "N (indexer or node history not checked)" [403] | none | STILL BLOCKED | check the indexer
M508 | Pendle principal tokens to maturity | "no (probed 2026-11-11 ... nothing kept)" [415] | none. `data/boros` is Boros rate markets, not PT prices | STILL BLOCKED | fetch PT price history
M514 | Spot BTC ETF net flows | "N daily flow history (Farside returned 403" [421] | none. Macro has no ETF flows | STILL BLOCKED | none
M517 | Visible Hyperliquid TWAP | "N fills by block (node_fills_by_block needs a non-validating node" [424] | `data/hyperliquid`: candles and funding only | STILL BLOCKED | node access
M518 | Buyback coverage vs unlocks | "N buyback and unlock histories (DefiLlama holders-revenue 403" [425] | unlocks: `recorders/unlocks` (DefiLlama daily files, 2026-10-20 to 11-06); `data/unlocks` named in provenance but absent. Buyback history not held | PARTLY | emission schedule from recorders/unlocks; a buyback source is still needed
M519 | S&P 500 additions after the close | "N time-stamped S&P DJI announcement archive" [426] | `events/tradfi_calendar`: Nasdaq halts only. No S&P announcements | STILL BLOCKED | none

## Top candidates (RESOLVED or PARTLY, by how directly the held data answers the method)

1. **M284 (IV surface RV).** BTC and ETH option trades with IV by strike and expiry, 2022-01 to 2026-10 (`deribit_trades/*/flow`), and chain snapshots since 2026-10-21. This is the most direct answer, but only for crypto, not SPX.
2. **M445 (WASDE, wheat).** CBOT wheat settlements `databento/cmeterm_v3/settle_ZW.csv`, 2010 to 2026-10-30. The price leg is held. The consensus leg is not.
3. **M248 (put-call parity).** Deribit put and call prints by strike and expiry (2022 to 2026). Prints, not quotes. Confirm `binance_options` first.
4. **M249 (IV-regime structures).** Deribit IV history and cboe VIX family. Multi-leg fills still missing.
5. **M251 (term structure and momentum).** `data/coinm_1h` holds dated Binance coin-M contracts. Altcoin set is held; MEXC is not.
6. **M250 (synthetic-spot trend).** Binance spot_1h with klines_1h and funding. Run the Binance-only version first.
7. **M235 (GEX reclaim).** SqueezeMetrics daily GEX (2011 to 2026-11) resolves the vendor-GEX blocker. Intraday premium is still missing.
8. **M241 (cross-exchange perp pair).** Funding histories for about 12 venues. Books and fills still missing.
9. **M401, M400, M282 (MEXC notices and contracts).** `events/listings` max_lev and tick change events, `mexc/contracts` vintages, `mexc_ticker` cycle and cap from 2026-10-20.
10. **M495 (Deribit block RFQ).** Block prints held. RFQ requests not.
11. **M518 (buyback vs unlocks).** Unlock schedule in `recorders/unlocks`. Buyback source missing.
12. **M229 (book levels).** Binance price-level depth in `rawtape/rpibook`, about 10 days and 4 hours a day. Chart-level rule first.
13. **M279 and M280 (headlines and listings).** Binance announcement feed and OKX listing events, both forward-only and not the headline families named in the rows.
14. **M239 (cross-venue depth).** Depth held on Binance and Kraken. Fill and account ledger missing.
